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
LOCAL_PATH := device/samsung/a05m

include device/samsung/mt6768-common/mt6768.mk

# The common tree ships a generic partition flag file. Replace it with the
# A05-specific version below so /data, /persist and the Samsung protect
# partitions are described consistently.
PRODUCT_COPY_FILES := $(filter-out \
    %:recovery/root/system/etc/twrp.flags \
    %:recovery/root/system/etc/recovery.fstab \
    %:recovery/root/init.recovery.mt6768.rc, \
    $(PRODUCT_COPY_FILES))

# Copy the files
PRODUCT_COPY_FILES += $(call find-copy-subdir-files,*,device/samsung/a05m/recovery/root,recovery/root)
