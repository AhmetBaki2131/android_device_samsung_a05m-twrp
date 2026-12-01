#!/system/bin/sh
# A05 recovery-only diagnostic. Bounded; never mounts/writes raw partitions.
umask 077
LOG=/tmp/a05-boot-diag.txt
CACHE=/cache/recovery
RECOVERY_LOG=/tmp/recovery.log
if [ -f "$LOG" ]; then
    exit 0
fi
snapshot() {
    printf '\n=== A05DIAG sample %s ===\n' "$1"
    printf 'Kernel: '; uname -r
    printf 'Uptime: '; cat /proc/uptime
    printf 'Recovery service: '; getprop init.svc.recovery
    printf 'Vendor modules ready: '; getprop vendor.all.modules.ready
    printf 'Loaded module count: '; wc -l < /proc/modules
    printf '%s\n' 'Touch/display modules:'
    grep -Ei '^(chipone_tddi|focaltech_tp|gcore_tp|nt36528_tp|omnivision_tcm_core_module|sec_cmd|mediatek_drm|musb_hdrc|mtk_mmc_mod|panel_[^ ]*) ' /proc/modules 2>/dev/null | cut -d ' ' -f1-3
    printf '%s\n' 'Input device names:'
    grep '^N: Name=' /proc/bus/input/devices 2>/dev/null
    printf '%s\n' 'Selected kernel messages:'
    dmesg 2>/dev/null | grep -Ei 'A05DIAG|unknown symbol|disagrees about version|version magic|invalid module|module verification|unable to handle kernel|kernel panic|watchdog|chipone|focaltech|gcore|nt36528|omnivision|drm.*(fail|error)|init:.*(fail|error|recovery)' | grep -Eiv 'serial|imei|meid|macaddr|cpuid|password|token|keymaster|androidboot\.|https?://|/data/media' | tail -n 140
}
printf 'A05 boot diagnostics (no user files collected)\n' > "$LOG" || exit 0
n=0
while [ "$n" -lt 12 ]; do
    n=$((n + 1))
    snapshot "$n" >> "$LOG" 2>&1
    # Preserve a small status summary in the standard recovery log, if present.
    if [ -f "$RECOVERY_LOG" ] && [ ! -L "$RECOVERY_LOG" ]; then
        {
            printf 'A05DIAG: sample=%s kernel=%s recovery=%s modules_ready=%s\n' "$n" "$(uname -r)" "$(getprop init.svc.recovery)" "$(getprop vendor.all.modules.ready)"
            grep -Ei '^chipone_tddi |^focaltech_tp |^gcore_tp |^nt36528_tp |^omnivision_tcm_core_module ' /proc/modules 2>/dev/null | cut -d ' ' -f1-3
        } >> "$RECOVERY_LOG" 2>/dev/null
    fi
    # Persist only when /cache is already mounted read-write by recovery.
    if awk '$2=="/cache" && $4 ~ /(^|,)rw(,|$)/ { found=1 } END { exit !found }' /proc/mounts &&
       [ -d "$CACHE" ] && [ ! -L "$CACHE" ]; then
        tmp="$CACHE/a05-boot-diag.txt.tmp"
        out="$CACHE/a05-boot-diag.txt"
        if [ ! -L "$tmp" ] && [ ! -L "$out" ]; then
            if cat "$LOG" > "$tmp"; then
                mv -f "$tmp" "$out" && sync
            fi
        fi
    fi
    [ "$n" -lt 12 ] && sleep 5
done
exit 0
