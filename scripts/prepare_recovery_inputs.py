#!/usr/bin/env python3
"""Stage the self-contained A05 recovery kernel and module bundle."""
import gzip
import hashlib
import json
import re
import struct
import tarfile
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
BASE = TREE / "prebuilt"
MOD_DIR = TREE / "recovery/root/lib/modules"
EARLY = BASE / "recovery-early"
CFG = json.loads((EARLY / "bundle.json").read_text())

def require(condition, message):
    if not condition:
        raise SystemExit("Recovery input validation: " + message)

def verify(data, digest, name):
    require(hashlib.sha256(data).hexdigest() == digest, f"{name} checksum mismatch")

def write(path, data):
    if isinstance(data, str):
        data = data.encode()
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)

def canonical(name):
    return name.removesuffix(".ko").replace("-", "_")

def modinfo(data, name):
    require(data[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", data, 18)[0] == 183,
            name + ": not an AArch64 ELF64 module")
    shoff = struct.unpack_from("<Q", data, 40)[0]
    entsize, count, string_index = struct.unpack_from("<HHH", data, 58)
    require(entsize >= 64 and count and string_index < count and shoff + entsize * count <= len(data),
            name + ": invalid ELF section table")
    def section(index):
        pos = shoff + index * entsize
        offset, size = struct.unpack_from("<QQ", data, pos + 24)
        return struct.unpack_from("<I", data, pos)[0], offset, size
    _, offset, size = section(string_index)
    names = data[offset:offset + size]
    for i in range(count):
        n, offset, size = section(i)
        if names[n:].split(b"\0", 1)[0] == b".modinfo":
            info = {}
            for entry in data[offset:offset + size].split(b"\0"):
                if b"=" in entry:
                    key, value = entry.decode("ascii", "replace").split("=", 1)
                    info.setdefault(key, []).append(value)
            return info
    raise SystemExit(name + ": missing .modinfo")

def dep_map(text, available):
    deps = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        key, sep, values = line.partition(":")
        require(sep and key.startswith("/lib/modules/"), "invalid donor dependency line: " + line)
        paths = [key, *values.split()]
        require(all(p.startswith("/lib/modules/") and Path(p).name in available for p in paths),
                "donor dependency outside recovery ramdisk: " + line)
        name = Path(key).name
        require(name not in deps, "duplicate dependency entry: " + name)
        deps[name] = [Path(p).name for p in paths[1:]]
    return deps

def main():
    # The ROM's running kernel is irrelevant: recovery boots its own Image.gz.
    # Any replacement 6.6.x bundle must provide its matching module ABI and DTB.
    kernel = b"".join((BASE / name).read_bytes() for name in CFG["kernel_parts"])
    verify(kernel, CFG["kernel_sha256"], "kernel")
    match = re.search(rb"Linux version (6\.6\.\d+[^\x00\s]*) ", gzip.decompress(kernel))
    require(match is not None, "bundled kernel is not Linux 6.6.x")
    release = match.group(1).decode("ascii")
    verify((BASE / "dtb.img").read_bytes(), CFG["dtb_sha256"], "DTB")
    archive = EARLY / "modules.tar.gz"
    verify(archive.read_bytes(), CFG["early_archive_sha256"], "early module archive")
    runtime = CFG["extra_modules"]
    require(len(runtime) == len(set(runtime)), "duplicate extra module names")
    MOD_DIR.mkdir(parents=True, exist_ok=True)

    early = {}
    with tarfile.open(archive, "r:gz") as pack:
        for entry in pack:
            name = entry.name
            require(entry.isfile() and Path(name).name == name and name.endswith(".ko") and name not in early,
                    "invalid archive entry: " + name)
            early[name] = pack.extractfile(entry).read()
    require(len(early) == CFG["early_count"], "wrong early module count")
    require(not set(runtime) & set(early), "duplicate early/extra module")
    extras = {name: (MOD_DIR / name).read_bytes() for name in runtime}
    all_modules = {**early, **extras}
    require({p.name for p in MOD_DIR.glob("*.ko")} <= set(all_modules),
            "unexpected stale module(s) in recovery ramdisk")
    info = {name: modinfo(data, name) for name, data in all_modules.items()}
    names = {}
    for filename, meta in info.items():
        require(meta.get("vermagic", [""])[0].split(" ")[0] == release,
                filename + ": module vermagic does not match " + release)
        name = canonical(meta.get("name", [filename])[0])
        require(name == canonical(filename), filename + ": unexpected module name")
        require(name not in names, filename + ": duplicate module name")
        names[name] = filename

    # Preserve Samsung's exact early-boot dependency graph/load order.  The
    # supplemental drivers were taken from the matching vendor_dlkm set;
    # restore their dependencies on early modules from ELF .modinfo.
    deps = dep_map((EARLY / "modules.dep").read_text(), early)
    require(set(deps) == set(early), "early dependency metadata incomplete")
    extra_direct = {}
    for name in runtime:
        direct = []
        for item in info[name].get("depends", [""])[0].split(","):
            if item:
                require(canonical(item) in names, name + ": missing imported dependency " + item)
                direct.append(names[canonical(item)])
        extra_direct[name] = direct

    def extra_dependencies(name, stack=()):
        require(name not in stack, "cyclic extra module dependency: " + name)
        if name not in extra_direct:
            return deps[name]
        direct = extra_direct[name]
        result = list(dict.fromkeys(direct))
        for dep in direct:
            for item in extra_dependencies(dep, (*stack, name)):
                if item not in result:
                    result.append(item)
        return result

    for name in runtime:
        deps[name] = extra_dependencies(name)
    load = (EARLY / "modules.load.recovery").read_text().splitlines()
    require(len(load) == len(set(load)) and set(load) <= set(early), "bad early load order")
    extra_order = []
    def schedule(name):
        if name in early or name in extra_order:
            return
        for prerequisite in extra_direct[name]:
            schedule(prerequisite)
        extra_order.append(name)
    for name in runtime:
        schedule(name)
    load += extra_order
    require(len(load) == len(set(load)), "duplicate recovery module load")
    for important in CFG["required_modules"]:
        require(important in load, "critical module not scheduled: " + important)

    alias_lines = (EARLY / "modules.alias").read_text().splitlines()
    for name in runtime:
        alias_lines += ["alias " + a + " " + info[name]["name"][0] for a in info[name].get("alias", [])]
    softdep = (EARLY / "modules.softdep").read_text().splitlines()
    for name in runtime:
        softdep += ["softdep " + info[name]["name"][0] + " " + s for s in info[name].get("softdep", [])]
    for name, data in early.items():
        write(MOD_DIR / name, data)
    write(MOD_DIR / "modules.dep", "".join(
        "/lib/modules/" + name + ":" + (" " + " ".join("/lib/modules/" + d for d in dep) if dep else "") + "\n"
        for name, dep in deps.items()))
    write(MOD_DIR / "modules.alias", "\n".join(dict.fromkeys(alias_lines)) + "\n")
    write(MOD_DIR / "modules.softdep", "\n".join(dict.fromkeys(softdep)) + "\n")
    for filename in ("modules.load", "modules.load.recovery"):
        write(MOD_DIR / filename, "\n".join(load) + "\n")
    require(not (MOD_DIR / "modules.load.twrp").exists(), "unexpected second touch-module loader")
    write(BASE / "kernel", kernel)
    print(f"Recovery bundle: {release}; {len(early)} early + {len(runtime)} extra modules; {len(load)} load entries")

if __name__ == "__main__":
    main()
