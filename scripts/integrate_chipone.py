#!/usr/bin/env python3
"""Stage the verified ICNL9916C module into the boot-tested A05 recovery tree."""
import hashlib
import re
import sys
from pathlib import Path

MODULE = "chipone-tddi.ko"
SHA256 = "31079ce74b618331dac9a3a03e41fd694e297cc3631640e738226260e34c4db2"
DEPS = ("hardware_info.ko", "mtk_disp_notify.ko", "tp_notifier.ko")

def require(ok, message):
    if not ok:
        raise SystemExit("Chipone integration: " + message)

def stage(tree, candidate):
    root = tree / "recovery/root/lib/modules"
    original = list(root.glob("*.ko"))
    data = candidate.read_bytes()
    require(hashlib.sha256(data).hexdigest() == SHA256, "unverified candidate SHA256")
    require(data[:6] == b"\x7fELF\x02\x01" and data[18:20] == b"\xb7\x00",
            "candidate is not little-endian AArch64 ELF64")
    require(b"name=chipone_tddi\0" in data and
            b"depends=hardware_info,mtk_disp_notify,tp_notifier\0" in data,
            "candidate module metadata changed")
    require(len(original) == 194 and not (root / MODULE).exists(),
            "unexpected original module set")
    require(all((root / d).is_file() for d in DEPS), "supporting driver absent")
    board = tree / "BoardConfig.mk"
    old = board.read_text()
    new, changed = re.subn(r"(?m)^TW_LOAD_VENDOR_MODULES\s*:=.*$", 
                           "# Touch is provided by the verified recovery ramdisk.\nTW_LOAD_VENDOR_MODULES :=", old)
    require(changed == 1 and "sec_cmd.ko" in old, "unexpected vendor module configuration")
    board.write_text(new)
    for path in (root / "modules.load.recovery", root / "modules.load"):
        lines = path.read_text().splitlines()
        require(MODULE not in lines and "sec_cmd.ko" not in lines, "unexpected module load list")
        # Keep the complete original load order. New dependencies, if absent,
        # and the Chipone driver are loaded only after existing modules.
        lines.extend(d for d in DEPS if d not in lines)
        lines.append(MODULE)
        path.write_text("\n".join(lines) + "\n")
    dep = root / "modules.dep"
    deps_text = dep.read_text()
    for d in DEPS:
        require(f"/lib/modules/{d}:" in deps_text, "missing dependency metadata: " + d)
    require(f"/lib/modules/{MODULE}:" not in deps_text, "duplicate module dependency entry")
    dep.write_text(deps_text.rstrip("\n") + "\n/lib/modules/" + MODULE + ": " +
                   " ".join("/lib/modules/" + d for d in DEPS) + "\n")
    alias = root / "modules.alias"
    if alias.is_file():
        alias.write_text(alias.read_text().rstrip("\n") +
                         "\nalias of:N*T*Cchipone-tddi chipone_tddi\n" +
                         "alias of:N*T*Cchipone-tddiC* chipone_tddi\n")
    (root / MODULE).write_bytes(data)
    print("PASS: exact ABI-verified Chipone candidate; SHA256 " + SHA256)
    print("PASS: original 194 modules retained; Chipone and dependency load entries staged")
    print("PASS: no vendor ROM module import; no sec_cmd or forced module loading")

if __name__ == "__main__":
    stage(Path(sys.argv[1]), Path(sys.argv[2]))
