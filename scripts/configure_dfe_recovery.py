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

# 1. Fix /data in twrp.flags: remove stale FBE hint and obsolete length=-16384
#    (length=-16384 causes "Failed to mount '/data' (Invalid argument)" on unencrypted f2fs).
data_lines = [line for line in flags.splitlines() if line.split()[:1] == ["/data"]]
assert len(data_lines) == 1 and "length=-16384" in data_lines[0]
old_data_flag = data_lines[0]
new_data_flag = old_data_flag.replace(";fileencryption=aes-256-xts:aes-256-cts:v1", "")
new_data_flag = new_data_flag.replace("flags=length=-16384", 'flags=display="Data"')
flags = flags.replace(old_data_flag, new_data_flag, 1)

# 2. Allow exFAT SD cards in twrp.flags (/external_sd vfat -> auto)
new_flag_lines = []
for line in flags.splitlines():
    if line.split()[:2] == ["/external_sd", "vfat"]:
        line = line.replace("vfat", "auto", 1)
    new_flag_lines.append(line)
flags = "\n".join(new_flag_lines) + "\n"

# 3. Fix /data in recovery.fstab (remove ,length=-16384) and add ext4 fallback for /vendor
fstab_lines = fstab.splitlines()
out_fstab = []
fixed_data_fstab = False
added_vendor_ext4 = False
has_vendor_ext4 = any(l.split()[:3] == ["vendor", "/vendor", "ext4"] for l in fstab_lines)
for line in fstab_lines:
    parts = line.split()
    if parts[1:4] == ["/data", "f2fs", "defaults"] and "length=-16384" in line:
        line = line.replace(",length=-16384", "")
        fixed_data_fstab = True
    out_fstab.append(line)
    if not has_vendor_ext4 and parts[:3] == ["vendor", "/vendor", "erofs"]:
        out_fstab.append("vendor                                               /vendor       ext4         ro    avb,logical,first_stage_mount")
        added_vendor_ext4 = True
assert fixed_data_fstab, "Expected /data f2fs length=-16384 entry in recovery.fstab"

board_path.write_text(
    board.rstrip("\n")
    + "\n\n# DFE Neo test: do not import the ROM's unmodified on-disk fstab.\n"
    + "TW_SKIP_ADDITIONAL_FSTAB := true\n"
    + "# Exact Galaxy A05 (a05m) super partition dimensions from lpdump.\n"
    + "BOARD_SUPER_PARTITION_SIZE := 9227468800\n"
    + "BOARD_SAMSUNG_DYNAMIC_PARTITIONS_SIZE := 9221460192\n"
)
flags_path.write_text(flags)
fstab_path.write_text("\n".join(out_fstab) + "\n")
print(f"PASS: /data length=-16384 & FBE hint removed, /external_sd=auto, vendor_ext4_added={added_vendor_ext4}")
