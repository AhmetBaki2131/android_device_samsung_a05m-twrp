# ICNL9916C Chipone recovery driver

This is the exact GPL Chipone module from the successful [driver run #6](https://github.com/AhmetBaki2131/android_device_samsung_a05m-twrp/actions/runs/46722591456), commit `c925c7d9872c417266413b2c95edfea7d778f1d5` on `chipone-no-sec-cmd`. Its source, patch and ABI checker are retained in that branch. The kernel source used for the driver was [Theman-Fromfar/a05m-kernel-6.6 at 484470fc0088a2ea46282c0aafb428095c98a95a](https://github.com/Theman-Fromfar/a05m-kernel-6.6/tree/484470fc0088a2ea46282c0aafb428095c98a95a).
 
The original boot-tested 6.6.50 recovery kernel and board inputs are unchanged. The module is decompressed and checked by SHA-256 before staging into the local OrangeFox checkout; the final recovery image is checked to contain exactly that module and the original 194 drivers. No force-loading, symbol CRC patching, or ROM-hosted sec_cmd import is used.

The module was statically ABI-checked against the original recovery and corresponding source. Device-side loading, panel probing and input events have not yet been verified. This is specific to the tested Chipone ICNL9916C panel, not evidence of compatibility with all A05 hardware variants or all 6.6.x kernel ABIs.
