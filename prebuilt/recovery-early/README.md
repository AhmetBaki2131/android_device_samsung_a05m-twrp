# Self-contained Galaxy A05 recovery kernel bundle

Recovery boots the kernel embedded in its own recovery image. It does not
reuse the running Android ROM's kernel or vendor/system DLKM modules. Because
kernel modules have a versioned ABI, do not mix different Linux 6.6.x builds.

This bundle uses the matched A05 6.6.163 Image.gz, DTB and vendor_boot early
modules from the reference firmware, plus only the nine supplemental touch
and flashlight modules in the device tree. The early module archive and both
kernel parts are verified against bundle.json. The kernel is reconstructed
by scripts/prepare_recovery_inputs.py before the Android build begins; the
same script assembles the recovery's module manifests, checks each module's
vermagic and preserves the donor's early-boot load order.

The prebuilt recovery stack is designed to work independently of the
installed ROM's Linux 6.6.x patchlevel (for example 6.6.89, 6.6.162 or
6.6.163). Compatibility still depends on the A05 hardware/firmware variant
and must be tested on-device. To change the recovery kernel itself, replace
the entire matched bundle, update its hashes, and rebuild.
