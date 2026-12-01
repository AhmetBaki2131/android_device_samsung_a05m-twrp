#!/usr/bin/env bash
# Compile a separate module; never touch the known-working recovery image.
set -euo pipefail
root="$(pwd)"
kernel="$root/stock-src/kernel-6.6"
vendor="$root/stock-src/kernel/kernel_device_modules-6.6"
driver="$vendor/drivers/input/touchscreen/ICNL9916C"
out="$root/kernel-build"
result="$root/chipone-output"
base="$root/recovery/root/lib/modules"
mkdir -p "$out" "$result"
exec > >(tee "$root/chipone-build.log") 2>&1
test -f "$driver/cts_core.h"
test -f "$root/prebuilt/kernel"
# Use the actual recovery kernel's build configuration, not a guessed defconfig.
gzip -dc "$root/prebuilt/kernel" > "$out/original-Image"
"$kernel/scripts/extract-ikconfig" "$out/original-Image" > "$out/.config"
rm "$out/original-Image"
grep -qx 'CONFIG_MODVERSIONS=y' "$out/.config"
grep -qx 'CONFIG_MODULES=y' "$out/.config"
grep -qx 'CONFIG_TOUCHSCREEN_ICNL9916C=m' "$out/.config"
cp "$out/.config" "$out/original.config"
# The reference source's custom root integration is not part of the stock
# recovery kernel. Its absent Kconfig must not block stock-config reconstruction.
if grep -qE '^CONFIG_KSU=(y|m)# A local throwaway signing key is only for this source reconstruction.
# Do not weaken the original kernel's signature checks or distribute a rebuilt kernel.
"$kernel/scripts/config" --file "$out/.config" --set-str MODULE_SIG_KEY "certs/signing_key.pem"
# This is the vendor driver's existing compile-time factory interface guard.
python3 - "$driver/cts_core.h" <<'PY'
import re, sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text()
s, n = re.subn(r"(?m)^#define SEC_TSP_FACTORY_TEST[ \t]*$", "/* SEC_TSP_FACTORY_TEST disabled in recovery-only build */", s)
assert n == 1, "unexpected Chipone source layout"
p.write_text(s)
PY
flags=(
  -C "$kernel" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1
  "KCONFIG_EXT_PREFIX=$vendor/"
  "DEVICE_MODULES_REL_DIR=../kernel/kernel_device_modules-6.6"
  "DEVCIE_MODULES_INCLUDE=-I$vendor/include -I$vendor/include/uapi"
)
make "${flags[@]}" olddefconfig
grep -qx 'CONFIG_MODVERSIONS=y' "$out/.config"
grep -qx 'CONFIG_TOUCHSCREEN_ICNL9916C=m' "$out/.config"
test "$(make -s "${flags[@]}" kernelversion)" = 6.6.50
# A real kernel build is needed to obtain compiler-generated symbol CRCs.
make -j"$(nproc)" "${flags[@]}" vmlinux
if [ ! -s "$out/Module.symvers" ]; then
    test -s "$out/vmlinux.symvers"
    cp "$out/vmlinux.symvers" "$out/Module.symvers"
fi
# Import the actual export CRCs of the three dependency modules already embedded
# in the boot-tested recovery. No CRCs are guessed or rewritten.
/usr/bin/python3 scripts/chipone_abi.py exports "$base" > "$out/recovery-dependencies.symvers"
test -s "$out/recovery-dependencies.symvers"
make -j"$(nproc)" "${flags[@]}" M="$driver" \
    CONFIG_TOUCHSCREEN_ICNL9916C=m \
    "KCFLAGS=-I$vendor/include -I$vendor/include/uapi -I$vendor/drivers/gpu/drm/mediatek" \
    "KBUILD_EXTRA_SYMBOLS=$out/recovery-dependencies.symvers" modules
test -s "$driver/chipone-tddi.ko"
# The stock 6.6.50 module gives an additional reference for the normal touch imports.
curl --fail --location --retry 3 \
    'https://raw.githubusercontent.com/samsung-a05m/android_device_samsung_a05m-kernel/745f8cbf57db2dd1cb2c9c2e38bdfebfd9a22649/vendor_dlkm/chipone-tddi.ko' \
    -o "$out/stock-chipone.ko"
/usr/bin/python3 scripts/chipone_abi.py verify "$base" "$out/stock-chipone.ko" "$driver/chipone-tddi.ko" | tee "$result/abi-report.txt"
# Never publish the candidate if any dependency, CRC or section check failed.
cp "$driver/chipone-tddi.ko" "$result/"
(cd "$result" && sha256sum chipone-tddi.ko abi-report.txt > SHA256SUMS)
 "$out/.config"; then
    echo "The actual recovery config needs KernelSU; do not build a guessed ABI." >&2
    exit 1
fi
if [ ! -f "$kernel/drivers/kernelsu/Kconfig" ]; then
    python3 - "$kernel" <<'PY'
from pathlib import Path
import sys
kernel = Path(sys.argv[1])
p = kernel / "drivers/Kconfig"
s = p.read_text()
assert s.count('source "drivers/kernelsu/Kconfig"') == 1
p.write_text(s.replace('source "drivers/kernelsu/Kconfig"', '# Stock recovery reconstruction: no KernelSU'))
PY
fi
# A local throwaway signing key is only for this source reconstruction.
# Do not weaken the original kernel's signature checks or distribute a rebuilt kernel.
"$kernel/scripts/config" --file "$out/.config" --set-str MODULE_SIG_KEY "certs/signing_key.pem"
# This is the vendor driver's existing compile-time factory interface guard.
python3 - "$driver/cts_core.h" <<'PY'
import re, sys
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text()
s, n = re.subn(r"(?m)^#define SEC_TSP_FACTORY_TEST[ \t]*$", "/* SEC_TSP_FACTORY_TEST disabled in recovery-only build */", s)
assert n == 1, "unexpected Chipone source layout"
p.write_text(s)
PY
flags=(
  -C "$kernel" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1
  "KCONFIG_EXT_PREFIX=$vendor/"
  "DEVICE_MODULES_REL_DIR=../kernel/kernel_device_modules-6.6"
  "DEVCIE_MODULES_INCLUDE=-I$vendor/include -I$vendor/include/uapi"
)
make "${flags[@]}" olddefconfig
grep -qx 'CONFIG_MODVERSIONS=y' "$out/.config"
grep -qx 'CONFIG_TOUCHSCREEN_ICNL9916C=m' "$out/.config"
test "$(make -s "${flags[@]}" kernelversion)" = 6.6.50
# A real kernel build is needed to obtain compiler-generated symbol CRCs.
make -j"$(nproc)" "${flags[@]}" vmlinux
if [ ! -s "$out/Module.symvers" ]; then
    test -s "$out/vmlinux.symvers"
    cp "$out/vmlinux.symvers" "$out/Module.symvers"
fi
# Import the actual export CRCs of the three dependency modules already embedded
# in the boot-tested recovery. No CRCs are guessed or rewritten.
/usr/bin/python3 scripts/chipone_abi.py exports "$base" > "$out/recovery-dependencies.symvers"
test -s "$out/recovery-dependencies.symvers"
make -j"$(nproc)" "${flags[@]}" M="$driver" \
    CONFIG_TOUCHSCREEN_ICNL9916C=m \
    "KCFLAGS=-I$vendor/include -I$vendor/include/uapi -I$vendor/drivers/gpu/drm/mediatek" \
    "KBUILD_EXTRA_SYMBOLS=$out/recovery-dependencies.symvers" modules
test -s "$driver/chipone-tddi.ko"
# The stock 6.6.50 module gives an additional reference for the normal touch imports.
curl --fail --location --retry 3 \
    'https://raw.githubusercontent.com/samsung-a05m/android_device_samsung_a05m-kernel/745f8cbf57db2dd1cb2c9c2e38bdfebfd9a22649/vendor_dlkm/chipone-tddi.ko' \
    -o "$out/stock-chipone.ko"
/usr/bin/python3 scripts/chipone_abi.py verify "$base" "$out/stock-chipone.ko" "$driver/chipone-tddi.ko" | tee "$result/abi-report.txt"
# Never publish the candidate if any dependency, CRC or section check failed.
cp "$driver/chipone-tddi.ko" "$result/"
(cd "$result" && sha256sum chipone-tddi.ko abi-report.txt > SHA256SUMS)
