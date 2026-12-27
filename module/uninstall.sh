#!/system/bin/sh
# Cleanly uninstall the Dark Icon Engine APK and remove shared runtime files

pm uninstall io.rayxvyy.oneui9dark >/dev/null 2>&1
rm -rf /data/local/tmp/oneui9_dark_icons
am force-stop com.sec.android.app.launcher >/dev/null 2>&1
