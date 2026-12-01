# OrangeFox DFE Neo test (a05m)

This branch is a targeted test for the owner's existing unencrypted userdata setup.
It keeps the boot-tested diagnostic recovery's original 6.6.50 kernel, DTB, DTBO,
early kernel modules, AVB/image layout and diagnostic hooks. It does not patch
Android's vendor fstab, boot image, vbmeta, encryption state or user files.

At build time, adjust only the pinned local common checkout: use
`TW_SKIP_ADDITIONAL_FSTAB := true` and remove the old fileencryption hint from
its recovery-only `/data` twrp.flags entry. Keep the original -16384 length and
all other partitions unchanged. This is **not** a general-purpose recovery for
encrypted userdata. The usual diagnostic branch remains available as a fallback.

The screen may also be affected by automatic hardware-button mode/theme reload
when zero vendor touch modules load. This branch tests the fstab hypothesis;
it does not claim to repair the touchscreen or support decrypting encrypted data.
