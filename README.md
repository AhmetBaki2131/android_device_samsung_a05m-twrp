# Galaxy A05 OrangeFox boot baseline (diagnostic)

This branch restores the original upstream A05 recovery kernel, DTB, DTBO,
194 modules, firmware and device configuration from
`samsung-a05m/android_device_samsung_a05m-twrp@20132c1399d8b00204e65fc7b1fd825000c523d7`.
The shared device tree is pinned to `88bcd2e4249bac51a9c65118deaa57ef23736cc1`.
Only OrangeFox build-specific settings and the existing CI download fallback
are added. This is a separate test branch; the previous OrangeFox branch is unchanged.

The embedded recovery kernel does not depend on the installed ROM's 6.6.x
patch level. Static validation is not proof of a successful hardware boot.
