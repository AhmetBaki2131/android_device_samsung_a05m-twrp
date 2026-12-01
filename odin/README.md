# Odin packages

- recovery.tar.md5 contains only the validated recovery.img.
- recovery_with_vbmeta.tar.md5 contains the same recovery.img and the two
  owner-supplied vbmeta files, byte-for-byte, with original partition names.
  The top-level vbmeta has flags=3; vbmeta_system has flags=0. The chained
  public key matches, but this does not establish firmware/rollback compatibility
  or prove that a device will accept the images. No signature or flag is altered.

The second package is optional, firmware-specific, and may change verified-boot
behavior. Do not use it when the device is already configured for custom recovery.
Always retain the known-working recovery-only package and a firmware backup.
No other partitions, including vbmeta_vendor, are included.
