#!/usr/bin/env python3
"""Validate an A05 recovery image before making it downloadable."""
import gzip
import re
import hashlib
import json
import struct
import sys
import zipfile
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
PARTITION = 80740352
CFG = json.loads((TREE / "scripts/upstream-inputs.json").read_text())

def require(ok, message):
    if not ok:
        raise SystemExit("Recovery image validation: " + message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def validate_inputs():
    for path, expected in CFG["files"].items():
        data = (TREE / path).read_bytes()
        actual = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        require(actual == expected, "upstream boot input changed: " + path)
    moddir = TREE / "recovery/root/lib/modules"
    modules = set(moddir.glob("*.ko"))
    require(len(modules) == 194, "expected 194 original modules")
    load = (moddir / "modules.load.recovery").read_text().splitlines()
    require(all((moddir / name).is_file() for name in load if name.strip()),
            "missing original load entry")
    kernel = (TREE / "prebuilt/kernel").read_bytes()
    match = re.search(rb"Linux version (6\.6\.\d+[^\x00\s]*) ", gzip.decompress(kernel))
    require(match is not None, "kernel release is not 6.6.x")
    release = match.group(1)
    for path in modules:
        data = path.read_bytes()
        require(b"vermagic=" + release + b" " in data or
                b"vermagic=" + release + b"\0" in data,
                "module ABI mismatch: " + path.name)
    print(f"PASS: original recovery inputs, {release.decode()}, {len(modules)} modules")
    print(f"Kernel SHA256: {sha(kernel)}")
    print(f"DTB SHA256: {sha((TREE / 'prebuilt/dtb.img').read_bytes())}")

def cpio_modules(data):
    files = {}
    pos = 0
    while pos + 110 <= len(data):
        magic = data[pos:pos+6]
        require(magic in (b"070701", b"070702"), "invalid recovery cpio")
        size = int(data[pos+54:pos+62], 16)
        nsize = int(data[pos+94:pos+102], 16)
        name = data[pos+110:pos+110+nsize-1].decode().removeprefix("./")
        start = (pos+110+nsize+3) & ~3
        end = start + size
        require(end <= len(data), "truncated cpio entry")
        pos = (end+3) & ~3
        if name == "TRAILER!!!":
            return files
        if name.startswith("lib/modules/"):
            files[name.removeprefix("lib/modules/")] = data[start:end]
        elif name in ("init.recovery.mt6768.rc", "system/bin/a05-boot-diag.sh",
                      "system/etc/twrp.flags", "etc/twrp.flags"):
            files[name] = data[start:end]
    raise SystemExit("Recovery ramdisk has no cpio trailer")

def main():
    validate_inputs()
    if sys.argv[1] == "--inputs":
        return
    image = Path(sys.argv[1])
    img = image.read_bytes()
    require(len(img) <= PARTITION, f"image is {len(img)} bytes, physical partition is {PARTITION}")
    require(img[:8] == b"ANDROID!", "bad Android boot image magic")
    le = lambda offset, fmt: struct.unpack_from("<" + fmt, img, offset)[0]
    be = lambda data, offset, fmt: struct.unpack_from(">" + fmt, data, offset)[0]
    ksize, rsize, ssize, page, ver = [le(x, "I") for x in (8, 16, 24, 36, 40)]
    require(page == 4096 and ver == 2, "expected 4096-byte pages and boot header v2")
    align = lambda size: (size + page - 1) // page * page
    rd_off = page + align(ksize)
    dtbo_len, dtbo_off, dtb_len = le(1632, "I"), le(1636, "Q"), le(1648, "I")
    expected_dtbo_off = rd_off + align(rsize) + align(ssize)
    require(dtbo_len and dtbo_off == expected_dtbo_off, "invalid recovery DTBO layout")
    dtb_off = expected_dtbo_off + align(dtbo_len)
    require(ksize and rsize and dtb_len and dtb_off + dtb_len <= len(img),
            "kernel, ramdisk or DTB is truncated")
    require(sha(img[page:page+ksize]) == sha((TREE / "prebuilt/kernel").read_bytes()), "embedded kernel is not the staged kernel")
    require(sha(img[dtb_off:dtb_off+dtb_len]) == sha((TREE / "prebuilt/dtb.img").read_bytes()), "embedded DTB is not the staged DTB")
    require(img[dtbo_off:dtbo_off+dtbo_len] == (TREE / "prebuilt/dtbo.img").read_bytes(),
            "embedded recovery DTBO differs from device tree")

    require(img[-64:-60] == b"AVBf", "missing final AVB footer or extra bytes after it")
    f = img[-64:]
    original, vb_off, vb_size = (be(f, x, "Q") for x in (12, 20, 28))
    require(dtb_off + dtb_len <= original <= vb_off and vb_off + vb_size <= len(img)-64,
            "invalid AVB footer offsets")
    vb = img[vb_off:vb_off+vb_size]
    require(vb[:4] == b"AVB0", "invalid AVB metadata")
    auth = be(vb, 12, "Q")
    pos = 256 + auth + be(vb, 96, "Q")
    end = pos + be(vb, 104, "Q")
    require(end <= len(vb), "AVB descriptors outside metadata")
    verified = False
    while pos + 16 <= end:
        tag, size = be(vb, pos, "Q"), be(vb, pos+8, "Q")
        require(pos+16+size <= end, "truncated AVB descriptor")
        desc = vb[pos:pos+16+size]
        pos += 16 + size
        if tag != 2:
            continue
        require(len(desc) >= 132, "invalid hash descriptor")
        n, sl, dl = [be(desc, i, "I") for i in (56, 60, 64)]
        require(132+n+sl+dl <= len(desc), "invalid hash descriptor lengths")
        name = desc[132:132+n]
        if name != b"recovery":
            continue
        digest_size = be(desc, 16, "Q")
        alg = desc[24:56].split(b"\0", 1)[0].decode()
        salt = desc[132+n:132+n+sl]
        digest = desc[132+n+sl:132+n+sl+dl]
        require(digest_size == original, "AVB image size mismatch")
        require(hashlib.new(alg, salt + img[:digest_size]).digest() == digest, "recovery AVB digest mismatch")
        verified = True
    require(verified, "no recovery hash descriptor")

    modules = cpio_modules(gzip.decompress(img[rd_off:rd_off+rsize]))
    require(modules.get("system/bin/a05-boot-diag.sh") ==
            (TREE / "recovery/root/system/bin/a05-boot-diag.sh").read_bytes(),
            "diagnostic script missing or changed in ramdisk")
    require((TREE / "diagnostics/init.a05diag.rc").read_bytes() in
            modules.get("init.recovery.mt6768.rc", b""),
            "diagnostic init hooks missing from ramdisk")
    print("PASS: recovery diagnostics present in ramdisk")
    flags_files = [modules.get(name, b"") for name in ("system/etc/twrp.flags", "etc/twrp.flags")]
    flags_lines = [line for data in flags_files for line in data.decode("utf-8", "replace").splitlines()
                   if line.split()[:1] == ["/data"]]
    require(flags_lines, "missing userdata entry in recovery twrp.flags")
    require(all("length=-16384" not in line and not re.search(
                r"(?:fileencryption|forceencrypt|forcefdeorfbe|encryptable|metadata_encryption|keydirectory)=", line)
                for line in flags_lines), "unexpected encryption hint or obsolete length=-16384 in recovery twrp.flags")
    print("PASS: recovery-only DFE Neo fstab flags verified (no encryption hint, no obsolete length=-16384)")
    original_modules = TREE / "recovery/root/lib/modules"
    staged_tree = Path(sys.argv[2]) if len(sys.argv) > 2 else TREE
    staged = staged_tree / "recovery/root/lib/modules"
    if staged_tree != TREE:
        from integrate_chipone import MODULE, SHA256, DEPS
        for p in original_modules.glob("*.ko"):
            require((staged / p.name).read_bytes() == p.read_bytes(),
                    "original driver modified: " + p.name)
        require(sha((staged / MODULE).read_bytes()) == SHA256,
                "Chipone candidate does not match the ABI-verified build")
        require(len(list(staged.glob("*.ko"))) == 195, "unexpected staged module count")
        require("sec_cmd.ko" not in modules, "unwanted sec_cmd module")
        for name in ("modules.load", "modules.load.recovery"):
            entries = (staged / name).read_text().splitlines()
            require(entries[-1] == MODULE and all(d in entries for d in DEPS),
                    "Chipone load order or dependencies missing: " + name)
        require(len([k for k in modules if k.endswith(".ko")]) == 195,
                "unexpected embedded module count")
        print("PASS: all 194 original drivers retained; exact verified Chipone driver staged")
    expected = [p for p in staged.iterdir() if p.is_file()]
    for p in expected:
        require(modules.get(p.name) == p.read_bytes(), "ramdisk module/metadata mismatch: " + p.name)
    for p in image.parent.glob("OrangeFox*.img"):
        require(sha(p.read_bytes()) == sha(img), "alternate image differs: " + p.name)
    for p in image.parent.glob("OrangeFox*.zip"):
        with zipfile.ZipFile(p) as bundle:
            require(bundle.read("recovery.img") == img, "installer recovery.img differs: " + p.name)
    print(f"PASS: {image.name}; {len(img)}/{PARTITION} bytes; "
          f"{len([p for p in expected if p.suffix == '.ko'])} matching embedded modules; SHA256 {sha(img)}")

if __name__ == "__main__":
    main()
