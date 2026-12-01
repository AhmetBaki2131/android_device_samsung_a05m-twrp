#!/usr/bin/env python3
"""Read real ARM64 ELF symbol versions; never rewrite a candidate's ABI."""
import hashlib
import struct
import sys
from pathlib import Path
from elftools.elf.elffile import ELFFile

DEPS = ("tp_notifier", "hardware_info", "mtk_disp_notify")
REFERENCE = "06a7a43267e08233d76c773a92a6d6202c9c64e3"

def require(condition, message):
    if not condition:
        raise SystemExit(message)

def info(path):
    with path.open("rb") as fh:
        e = ELFFile(fh)
        require(e["e_machine"] == "EM_AARCH64" and e.little_endian
                and e.elfclass == 64, f"Not ARM64 LE ELF: {path}")
        md = {}
        for entry in e.get_section_by_name(".modinfo").data().split(b"\0"):
            if b"=" in entry:
                k, v = entry.split(b"=", 1)
                md[k.decode()] = v.decode()
        sec = e.get_section_by_name("__versions")
        require(sec is not None, f"No modversions: {path}")
        data = sec.data()
        require(len(data) % 64 == 0, f"Unexpected version records: {path}")
        imports = {}
        for p in range(0, len(data), 64):
            name = data[p+8:p+64].split(b"\0", 1)[0].decode()
            imports[name] = struct.unpack_from("<I", data, p)[0]
        table = e.get_section_by_name(".symtab")
        require(table is not None, f"No symbol table: {path}")
        symbols = {s.name: s for s in table.iter_symbols()}
        exports = {}
        for name, sym in symbols.items():
            if not name.startswith("__crc_"):
                continue
            exported = name[6:]
            entry = symbols.get("__ksymtab_" + exported)
            require(entry is not None, f"No export table for {exported} in {path}")
            idx = entry["st_shndx"]
            require(isinstance(idx, int), f"Unexpected export section: {exported}")
            kind = e.get_section(idx).name
            require(kind in ("__ksymtab", "__ksymtab_gpl"), f"Unknown export kind {kind}")
            idx = sym["st_shndx"]
            value = sym["st_value"]
            if idx == "SHN_ABS":
                crc = value
            else:
                require(isinstance(idx, int), f"Unknown CRC section: {exported}")
                crc = struct.unpack_from("<I", e.get_section(idx).data(), value)[0]
            ns_sym = symbols.get("__kstrtabns_" + exported)
            namespace = ""
            if ns_sym is not None:
                raw = e.get_section(ns_sym["st_shndx"]).data()
                namespace = raw[ns_sym["st_value"]:].split(b"\0", 1)[0].decode()
            exports[exported] = (crc, "EXPORT_SYMBOL_GPL" if kind.endswith("_gpl") else "EXPORT_SYMBOL", namespace)
        return md, imports, exports

def emit(base):
    for dep in DEPS:
        _, _, exports = info(base / (dep + ".ko"))
        require(exports, f"No exported symbols for {dep}")
        for name, (crc, kind, ns) in sorted(exports.items()):
            print(f"0x{crc:08x}\t{name}\t{dep}\t{kind}\t{ns}")

def verify(base, reference, candidate):
    raw = reference.read_bytes()
    require(hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == REFERENCE,
            "Pinned stock reference hash mismatch")
    ref_md, ref_imports, _ = info(reference)
    md, imports, _ = info(candidate)
    declared = set(filter(None, md.get("depends", "").split(",")))
    require(declared.issubset(DEPS), f"Unexpected dependencies: {declared}")
    require(not any("sec_cmd" in name for name in imports),
            "sec_cmd is still an imported symbol")
    require("sec_cmd" not in md.get("depends", ""), "sec_cmd is still a dependency")
    require(md.get("name") == ref_md.get("name") == "chipone_tddi", "Unexpected module name")
    baseline = [info(base / (name + ".ko")) for name in DEPS]
    require(all(m[0]["vermagic"].split()[1:] == md["vermagic"].split()[1:]
                for m in baseline), "Vermagic feature flags differ")
    require(md["vermagic"].split()[0].startswith("6.6.50"), "Not a 6.6.50 build")
    for m in baseline:
        require(m[1].get("module_layout") == imports.get("module_layout")
                == ref_imports.get("module_layout"), "module_layout CRC mismatch")
    matched = set()
    for path in sorted(base.glob("*.ko")):
        _, observed, exported = info(path)
        for name, crc in imports.items():
            if name in observed:
                require(crc == observed[name], f"ABI conflict in {path.name}: {name}")
                matched.add(name)
            if name in exported:
                require(crc == exported[name][0], f"Export CRC conflict in {path.name}: {name}")
                matched.add(name)
    for name, crc in imports.items():
        if name in ref_imports:
            require(crc == ref_imports[name], f"Different stock import CRC: {name}")
        else:
            require(name in matched, f"Unverified additional import: {name}")
    print("PASS: no sec_cmd imports or dependency")
    print("PASS: original recovery module_layout, ARM64 and vermagic features match")
    print(f"PASS: {len(imports)} imports checked; {len(matched)} also observed in working recovery modules")
    print("Static ABI verification only; the running recovery kernel must still accept")
    print("the module and the actual ICNL9916C panel must be tested. No forced loading.")

if __name__ == "__main__":
    command, base, *args = sys.argv[1:]
    if command == "exports":
        emit(Path(base))
    elif command == "verify":
        verify(Path(base), *map(Path, args))
    else:
        raise SystemExit("unknown operation")
