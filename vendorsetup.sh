#!/usr/bin/env bash
# OrangeFox Recovery configuration for Samsung Galaxy A05 (a05m).

DEVICE_PATH="device/samsung/a05m"
COMMON_PATH="device/samsung/mt6768-common"

echo "Configuring OrangeFox for Samsung Galaxy A05 (a05m)"

# Prepare the recovery-only kernel and matching modules before Android make
# evaluates PRODUCT_COPY_FILES. This also supports standalone local builds.
if ! python3 "$DEVICE_PATH/scripts/prepare_recovery_inputs.py"; then
    echo "Failed to prepare the self-contained A05 recovery bundle" >&2
    return 1 2>/dev/null || exit 1
fi

if [ ! -d "$COMMON_PATH" ]; then
    git clone https://github.com/samsung-a05m/android_recovery_samsung_mt6768-common.git "$COMMON_PATH"
fi

# Galaxy A05 is A-only and has a dedicated recovery partition. Do not set
# FOX_AB_DEVICE or FOX_VIRTUAL_AB_DEVICE.
export ALLOW_MISSING_DEPENDENCIES=true
export FOX_BUILD_DEVICE=a05m
export TARGET_ARCH=arm64
export LC_ALL=C

export FOX_BUILD_TYPE=Unofficial
export OF_MAINTAINER="AhmetBaki2131"
export TARGET_DEVICE_ALT="a05m,a055m,a055f,SM-A055F,SM-A055M"
export FOX_TARGET_DEVICES="a05m,a055m,a055f,SM-A055F,SM-A055M"

export FOX_RECOVERY_INSTALL_PARTITION="/dev/block/by-name/recovery"
# OrangeFox uses a 1080-wide virtual canvas for non-16:9 displays. The A05
# panel is 20:9, so the documented value is 20 * 120 rather than the physical
# 1600-pixel panel height.
export OF_SCREEN_H=2400
export OF_STATUS_INDENT_LEFT=48
export OF_STATUS_INDENT_RIGHT=48
export OF_USE_LPTOOLS=1
export OF_USE_TWRP_SAR_DETECT=1
export OF_PATCH_AVB20=1
export OF_NO_SPLASH_CHANGE=1
export OF_NO_ADDITIONAL_MIUI_PROPS_CHECK=1
export OF_DISABLE_MIUI_SPECIFIC_FEATURES=1
export OF_NO_MIUI_PATCH_WARNING=1
export OF_QUICK_BACKUP_LIST="/boot;/recovery;/dtbo;/vbmeta;/vendor_boot;"

# OrangeFox expects a LED-class directory containing a file named
# "brightness". Samsung's A05 flashlight driver exposes the same control as
# flashlight_torch, so init.recovery.mt6768.rc provides this compatibility
# directory after the vendor modules are loaded.
export OF_FLASHLIGHT_ENABLE=1
export OF_FL_PATH1="/tmp/orangefox-flashlight"

export OF_USE_MAGISKBOOT=1
export OF_USE_MAGISKBOOT_FOR_ALL_PATCHES=1
export OF_FORCE_PREBUILT_KERNEL=1

# The inherited common tree disables crypto/FBE. Keep OrangeFox aligned with
# that choice; the A05-specific twrp.flags must not advertise FBE either.
export OF_DONT_PATCH_ENCRYPTED_DEVICE=1

# Apply the shared Samsung JDM patches once when building a full source tree.
if [ -f "$COMMON_PATH/patches/01.TWRP-Samsung-JDM-Vibration.patch" ] && \
   ! grep -q "USE_SAMSUNG_JDM_HAPTICS" bootable/recovery/minuitwrp/events.cpp 2>/dev/null; then
    if ! patch --forward -p1 --no-backup-if-mismatch \
        < "$COMMON_PATH/patches/01.TWRP-Samsung-JDM-Vibration.patch"; then
        echo "Warning: Samsung JDM vibration patch returned a non-zero status; continuing with applied hunks." >&2
    fi
fi

if [ -f "$COMMON_PATH/patches/02.TWRP-Add-Max-Vibration-Intensity.patch" ] && \
   ! grep -q "max_vibration_intensity" bootable/recovery/minuitwrp/events.cpp 2>/dev/null; then
    if ! patch --forward -p1 --no-backup-if-mismatch \
        < "$COMMON_PATH/patches/02.TWRP-Add-Max-Vibration-Intensity.patch"; then
        echo "Warning: maximum vibration patch returned a non-zero status; continuing with applied hunks." >&2
    fi
fi

if [ -n "${FOX_BUILD_LOG_FILE:-}" ] && [ -f "$FOX_BUILD_LOG_FILE" ]; then
    export | grep -E " (FOX_|OF_|TARGET_|TW_)" >> "$FOX_BUILD_LOG_FILE"
fi

# This file is sourced by envsetup under `set -e`. Keep optional checks above
# from becoming the script's exit status when their conditions are false.
true
