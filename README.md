# OrangeFox device tree for Samsung Galaxy A05

Local OrangeFox adaptation of the Galaxy A05 (`a05m`) TWRP device tree. It
targets the dedicated recovery partition and uses the prebuilt kernel, DTB and
DTBO already supplied by the original project.

## Source layout

- Device tree: `device/samsung/a05m`
- Common recovery tree: `device/samsung/mt6768-common`
- Recommended OrangeFox manifest: `fox_12.1`
- Build target: `recoveryimage`

## Build

```bash
export ALLOW_MISSING_DEPENDENCIES=true
export FOX_BUILD_DEVICE=a05m
export LC_ALL=C

source build/envsetup.sh
source device/samsung/a05m/vendorsetup.sh
lunch twrp_a05m-eng
mka adbd recoveryimage
```

The expected image is under `out/target/product/a05m/`.

## Current limitations

- `/data` decryption is not enabled in the inherited common tree. Internal
  storage remains encrypted until the correct Samsung/MediaTek Android 15 FBE
  dependencies are added and tested on-device.
- Flashing, backup/restore, MTP, external SD/OTG, fastbootd, touch, brightness
  and vibration must be tested on a real SM-A055F/SM-A055M before release.
- The `prebuilt-163` kernel/module set is not used because it failed to boot on
  the tested firmware. CI keeps the original recovery kernel and DT images.
- This configuration is intentionally marked `Unofficial`.
