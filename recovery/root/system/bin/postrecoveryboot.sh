#!/system/bin/sh

# Allow OrangeFox to finish recovery-side actions requested from Android.
[ -f /sbin/from_fox_sd.sh ] && source /sbin/from_fox_sd.sh

exit 0
