#!/usr/bin/env python3
"""Configure the pinned, runner-local common tree for the already-unencrypted DFE Neo test.

Never modify the installed ROM or device partitions. The baseline kernel, init,
device partition geometry and firmware are intentionally kept unchanged.
"""
import sys
from pathlib import Path

common = Path(sys.argv[1])
board_path = common / "BoardConfigCommon.mk"
flags_path = common / "recovery/root/system/etc/twrp.flags"
fstab_path = common / "recovery/root/system/etc/recovery.fstab"

board = board_path.read_text()
flags = flags_path.read_text()
fstab = fstab_path.read_text()
assert "TW_SKIP_ADDITIONAL_FSTAB" not in board
assert "TW_INCLUDE_CRYPTO := false" in board
data = [line for line in flags.splitlines() if line.split()[:1] == ["/data"]]
assert len(data) == 1 and "length=-16384" in data[0]
old = ";fileencryption=aes-256-xts:aes-256-cts:v1"
assert data[0].count(old) == 1
assert any(line.split()[1:4] == ["/data", "f2fs", "defaults"]
           and "length=-16384" in line and "fileencryption" not in line
           for line in fstab.splitlines())
board_path.write_text(board.rstrip("\n") + "\n\n# DFE Neo test: do not import the ROM's unmodified on-disk fstab.\nTW_SKIP_ADDITIONAL_FSTAB := true\n")
flags_path.write_text(flags.replace(data[0], data[0].replace(old, ""), 1))
print("PASS: only recovery /data's stale FBE hint removed; recovery fstab is authoritative")
