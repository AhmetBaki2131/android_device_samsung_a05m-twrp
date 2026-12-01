#!/usr/bin/env python3
"""Package already-validated recovery and optional, owner-supplied vbmeta images."""
import hashlib
import struct
import sys
import tarfile
from pathlib import Path

EXPECTED = {
    "vbmeta.img": ("420ede577a4dcdda3ba6a694398b4830fd731cce1c6a4afdd3e1f4c0481c156f", 3),
    "vbmeta_system.img": ("ec3d029886da9300b70a72382ad476ac07ad9bfdaeededf6fa022c429af6e243", 0),
}

def validate_vbmeta(path):
    data = path.read_bytes()
    digest, flags = EXPECTED[path.name]
    if (len(data) != 4096 or data[:4] != b"AVB0" or
        hashlib.sha256(data).hexdigest() != digest or
        struct.unpack_from(">I", data, 120)[0] != flags):
        raise SystemExit(f"Unexpected owner-supplied vbmeta content: {path.name}")
    return data

def write_package(out, name, files):
    dest = out / (name + ".tar.md5")
    tmp = out / (name + ".tar.tmp")
    try:
        with tarfile.open(tmp, "w", format=tarfile.USTAR_FORMAT) as archive:
            for source in files:
                archive.add(source, arcname=source.name, recursive=False)
        with tarfile.open(tmp, "r:") as archive:
            assert archive.getnames() == [p.name for p in files]
            for source in files:
                actual = archive.extractfile(source.name).read()
                if actual != source.read_bytes():
                    raise SystemExit(f"Odin archive payload differs: {source.name}")
        raw = tmp.read_bytes()
        footer = (hashlib.md5(raw).hexdigest() + "  " + name + ".tar\n").encode()
        with tmp.open("ab") as writer:
            writer.write(footer)
        assert tmp.read_bytes() == raw + footer
        tmp.replace(dest)
        print(f"PASS: {dest.name}, verified payload(s) + Odin MD5")
    finally:
        if tmp.exists():
            tmp.unlink()

def main():
    out, vbmeta = map(Path, sys.argv[1:])
    recovery = out / "recovery.img"
    if not recovery.is_file():
        raise SystemExit("No validated recovery.img")
    files = [vbmeta / name for name in EXPECTED]
    primary, chain = map(validate_vbmeta, files)
    # Confirm the system vbmeta public key matches the primary chain descriptor.
    q = lambda b, o: struct.unpack_from(">Q", b, o)[0]
    aux = 256 + q(chain, 12)
    key_start = aux + q(chain, 64)
    key = chain[key_start:key_start + q(chain, 72)]
    aux0 = 256 + q(primary, 12)
    pos = aux0 + q(primary, 96)
    end = pos + q(primary, 104)
    found = False
    while pos < end:
        tag, length = struct.unpack_from(">QQ", primary, pos)
        stop = pos + 16 + length
        if stop > end or length == 0:
            raise SystemExit("Invalid primary vbmeta descriptor")
        if tag == 4:
            desc = primary[pos:stop]
            _, nlen, klen = struct.unpack_from(">III", desc, 16)
            if desc[92:92+nlen] == b"vbmeta_system":
                found = desc[92+nlen:92+nlen+klen] == key
        pos = stop
    if not found:
        raise SystemExit("vbmeta_system chained key mismatch")
    print("PASS: supplied vbmeta file hashes, header flags, and chained public key")
    write_package(out, "recovery", [recovery])
    write_package(out, "recovery_with_vbmeta", [recovery, *files])

if __name__ == "__main__":
    main()
