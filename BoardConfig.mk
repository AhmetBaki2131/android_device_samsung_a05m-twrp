#
# Copyright (C) 2025 The Android Open Source Project
# Copyright (C) 2025 The TWRP Open Source Project
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

DEVICE_PATH := device/samsung/a05m

# Common
include device/samsung/mt6768-common/BoardConfigCommon.mk

# /data is intentionally unencrypted on this recovery target.  The common
# tree assigns the crypto switches the literal value "false"; leaving the
# variables defined can still activate #ifdef-based OrangeFox startup paths.
# Undefine them completely so recovery mounts /data directly and never opens
# the default-password decrypt page.
TW_INCLUDE_CRYPTO :=
TW_INCLUDE_CRYPTO_FBE :=
TW_INCLUDE_FBE_METADATA_DECRYPT :=

# Assert
TARGET_OTA_ASSERT_DEVICE := a05m

# Bootloader
TARGET_BOOTLOADER_BOARD_NAME := a05m

# Display
TARGET_SCREEN_DENSITY := 300
TARGET_SCREEN_WIDTH := 720
TARGET_SCREEN_HEIGHT := 1600
TARGET_RECOVERY_PIXEL_FORMAT := RGBX_8888
TW_FRAMERATE := 60
# OrangeFox renders through minuitwrp/pixelflinger and presents with DRM on
# this device; declaring Vulkan does not accelerate the GUI and only pulls in
# graphics components that recovery never uses.
TARGET_USES_VULKAN :=
# Avoid a panel blank/unblank cycle while OrangeFox is still switching GUI
# packages. The A05 panel is already initialized by the recovery kernel.
TW_SCREEN_BLANK_ON_BOOT := false
TW_NO_SCREEN_BLANK := true

# Kernel
BOARD_BOOTIMG_HEADER_VERSION := 2
BOARD_KERNEL_BASE := 0x40078000
BOARD_KERNEL_CMDLINE := bootopt=64S3,32N2,64N2 loop.max_part=7
BOARD_KERNEL_PAGESIZE := 4096
BOARD_RAMDISK_OFFSET := 0x07c08000
BOARD_KERNEL_TAGS_OFFSET := 0x0bc08000
BOARD_MKBOOTIMG_ARGS += --header_version $(BOARD_BOOTIMG_HEADER_VERSION)
BOARD_MKBOOTIMG_ARGS += --ramdisk_offset $(BOARD_RAMDISK_OFFSET)
BOARD_MKBOOTIMG_ARGS += --tags_offset $(BOARD_KERNEL_TAGS_OFFSET)
BOARD_KERNEL_IMAGE_NAME := Image
BOARD_INCLUDE_DTB_IN_BOOTIMG := true
BOARD_KERNEL_SEPARATED_DTBO := true

# Kernel - prebuilt
TARGET_FORCE_PREBUILT_KERNEL := true
ifeq ($(TARGET_FORCE_PREBUILT_KERNEL),true)
TARGET_PREBUILT_KERNEL := $(DEVICE_PATH)/prebuilt/kernel
TARGET_PREBUILT_DTB := $(DEVICE_PATH)/prebuilt/dtb.img
BOARD_MKBOOTIMG_ARGS += --dtb $(TARGET_PREBUILT_DTB)
BOARD_INCLUDE_DTB_IN_BOOTIMG := 
BOARD_PREBUILT_DTBOIMAGE := $(DEVICE_PATH)/prebuilt/dtbo.img
BOARD_KERNEL_SEPARATED_DTBO := 
endif

# Partitions
BOARD_BOOTIMAGE_PARTITION_SIZE := 80740352
BOARD_RECOVERYIMAGE_PARTITION_SIZE := 80740352
# Exact Galaxy A05 (a05m) super partition dimensions from lpdump (overrides
# the 100 MB undersized placeholder in mt6768-common).
BOARD_SUPER_PARTITION_SIZE := 9227468800
BOARD_SAMSUNG_DYNAMIC_PARTITIONS_SIZE := 9221460192
BOARD_SAMSUNG_DYNAMIC_PARTITIONS_PARTITION_LIST := system vendor product odm system_ext system_dlkm vendor_dlkm odm_dlkm
TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/recovery/root/system/etc/recovery.fstab

# The self-contained matching Linux 6.6.x kernel/module bundle is loaded once
# through modules.load.recovery, independently of the installed ROM kernel.
# Do not also list input modules here: that would load touch drivers twice.

# A05 TWRP specific
TW_MTP_DEVICE := "Galaxy A05"
TW_Y_OFFSET := 0
TW_H_OFFSET := 0
TW_MAX_BRIGHTNESS := 255
TW_INCLUDE_FB2PNG := true
# Keep logcat available for hardware bring-up, but avoid recording every input
# event in normal recovery use. Event logging adds unnecessary work on the A05
# and was only useful while initially identifying the touch device.
TWRP_EVENT_LOGGING := false

# Trim non-resident debugging/scripting features inherited from mt6768-common.
# Native recovery.log remains available, while Python and Android logd are not
# needed for flashing, backup, MTP, OTG, fastbootd or Samsung download mode.
TW_INCLUDE_PYTHON :=
TW_EXCLUDE_PYTHON := true
TWRP_INCLUDE_LOGCAT :=
TARGET_USES_LOGD :=

# Properties
TARGET_SYSTEM_PROP += $(DEVICE_PATH)/system.prop

# Maintainer
TW_DEVICE_VERSION := Galaxy_A05
