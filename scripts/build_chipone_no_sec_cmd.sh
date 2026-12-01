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
if grep -qE '^CONFIG_KSU=(y|m)$' "$out/.config"; then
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
# Samsung's Makefile.autofdo resolves the profile relative to ROOT_DIR.
# Keep the original profile and config instead of disabling AutoFDO.
export ROOT_DIR="$root/stock-src/kernel"
if grep -qx 'CONFIG_AUTOFDO_CLANG=y' "$out/.config"; then
    test -s "$ROOT_DIR/kernel_device_modules-6.6/profile/kernel.afdo"
    test "$(git hash-object "$ROOT_DIR/kernel_device_modules-6.6/profile/kernel.afdo")" = 5f28896f368df64739ff74d3aa4e4abd898c11d3
fi
# Kconfig accepts a path relative to srctree; drivers/Makefile prepends
# srctree to KCONFIG_EXT_PREFIX, so an absolute prefix is invalid.
vendor_rel="$(realpath --relative-to="$kernel" "$vendor")"
case "$vendor_rel" in
  /*) echo "KCONFIG_EXT_PREFIX must be relative to the kernel tree" >&2; exit 1 ;;
esac
for input in Kconfig.ext Makefile.ext; do
    test -f "$kernel/$vendor_rel/$input"
    test "$(realpath "$kernel/$vendor_rel/$input")" = "$(realpath "$vendor/$input")"
done
printf 'Kernel tree: %s\nDevice modules prefix: %s/\n' "$kernel" "$vendor_rel"
flags=(
  -C "$kernel" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1
  "ROOT_DIR=$ROOT_DIR"
  "KCONFIG_EXT_PREFIX=$vendor_rel/"
  "DEVICE_MODULES_REL_DIR=$vendor_rel"
  "DEVCIE_MODULES_INCLUDE=-I$vendor/include -I$vendor/include/uapi"
)
make "${flags[@]}" olddefconfig
# Record source reconstruction changes for ABI debugging; do not hide them.
diff -u "$out/original.config" "$out/.config" > "$result/config-diff.txt" || test $? -eq 1
grep -qx 'CONFIG_MODVERSIONS=y' "$out/.config"
grep -qx 'CONFIG_TOUCHSCREEN_ICNL9916C=m' "$out/.config"
test "$(make -s "${flags[@]}" kernelversion)" = 6.6.50
# A real kernel build is needed to obtain compiler-generated symbol CRCs.
# The vmlinux target alone does not generate scripts/module.lds, which
# scripts/Makefile.modfinal requires for every external module.
make -j"$(nproc)" "${flags[@]}" modules_prepare
test -s "$out/scripts/module.lds"
test -s "$out/include/generated/autoconf.h"
test -s "$out/include/config/auto.conf"
echo "PASS: external module linker script and generated headers prepared"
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
test -s "$driver/chipone-tddi.mod.c"
echo "PASS: Chipone final module link"
# The stock 6.6.50 module gives an additional reference for the normal touch imports.
curl --fail --location --retry 3 \
    'https://raw.githubusercontent.com/samsung-a05m/android_device_samsung_a05m-kernel/745f8cbf57db2dd1cb2c9c2e38bdfebfd9a22649/vendor_dlkm/chipone-tddi.ko' \
    -o "$out/stock-chipone.ko"
/usr/bin/python3 scripts/chipone_abi.py verify "$base" "$out/stock-chipone.ko" "$driver/chipone-tddi.ko" | tee "$result/abi-report.txt"
# Never publish the candidate if any dependency, CRC or section check failed.
cp "$driver/chipone-tddi.ko" "$result/"
(cd "$result" && sha256sum chipone-tddi.ko abi-report.txt > SHA256SUMS)
