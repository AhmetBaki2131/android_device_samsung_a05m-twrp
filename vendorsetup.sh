#!/usr/bin/env bash
# OrangeFox-specific settings only; use the original A05 recovery device tree.
export ALLOW_MISSING_DEPENDENCIES=true
export FOX_BUILD_DEVICE=a05m
export FOX_BUILD_TYPE=Unofficial
export OF_MAINTAINER="AhmetBaki2131"
export TARGET_DEVICE_ALT="a05m,a055m,a055f,SM-A055F,SM-A055M"
export FOX_TARGET_DEVICES="a05m,a055m,a055f,SM-A055F,SM-A055M"
export FOX_RECOVERY_INSTALL_PARTITION="/dev/block/by-name/recovery"
export OF_SCREEN_H=2400
export OF_DISABLE_MIUI_SPECIFIC_FEATURES=1
export OF_NO_MIUI_PATCH_WARNING=1
export OF_NO_ADDITIONAL_MIUI_PROPS_CHECK=1
export OF_DONT_PATCH_ENCRYPTED_DEVICE=1
export OF_NO_TREBLE_COMPATIBILITY_CHECK=1
export OF_FORCE_PREBUILT_KERNEL=1
export OF_NO_SPLASH_CHANGE=1
# Keep the upstream Samsung JDM touch/haptic patches, without custom init hooks.
COMMON_PATH=device/samsung/mt6768-common
if ! grep -q "USE_SAMSUNG_JDM_HAPTICS" bootable/recovery/minuitwrp/events.cpp; then
    for file in "$COMMON_PATH"/patches/01*.patch "$COMMON_PATH"/patches/02*.patch; do
        if [ -f "$file" ]; then
            patch --forward -p1 --no-backup-if-mismatch < "$file" || echo "Review patch output: $file"
        fi
    done
fi
true
