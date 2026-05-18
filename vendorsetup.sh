#! /usr/bin/env bash
# by rsuntk

echo "Starting vendorsetup.sh"

[ ! -d device/samsung/mt6768-common ] && git clone https://github.com/rsuplaygrnd/android_recovery_samsung_mt6768-common.git device/samsung/mt6768-common || echo "Skipping common tree clone"

jdm_patches_exist=$(grep -q "USE_SAMSUNG_JDM_HAPTICS" bootable/recovery/minuitwrp/events.cpp; echo $?)

if [ $jdm_patches_exist != 0 ]; then
	patch -p1 --no-backup-if-mismatch < device/samsung/mt6768-common/patches/01*.patch
	patch -p1 --no-backup-if-mismatch < device/samsung/mt6768-common/patches/02*.patch
	echo "Patches applied."
else
	echo "Patches skipped because its already applied."
fi
