#!/system/bin/sh
# KernelSU / APatch / Magisk installer script

ui_print "========================================="
ui_print "  One UI 9 & iOS 27 Dark Icons (RRO)"
ui_print "  by rayxvyy"
ui_print "========================================="

API=$(getprop ro.build.version.sdk)
ONEUI_VER=$(getprop ro.build.version.oneui)
BRAND=$(getprop ro.product.brand)

ui_print "- Android SDK: ${API:-unknown}"
ui_print "- Device Brand: ${BRAND:-unknown}"
if [ -n "$ONEUI_VER" ]; then
    ui_print "- One UI Version Code: $ONEUI_VER"
fi

if [ -n "$API" ] && [ "$API" -lt 34 ]; then
    ui_print "! Warning: Built for Android 14-17 (API 34-37)."
fi

if [ "$KSU" = "true" ]; then
    ui_print "- KernelSU detected (ver: ${KSU_VER:-unknown})"
    ui_print "- Tip: Keep 'Umount modules by default' disabled in KernelSU Manager."
fi

# Preserve existing user style if upgrading
mkdir -p "$MODPATH/config"
OLD_STATE="/data/adb/modules/oneui9_dark_icons/config/state.conf"
if [ -f "$OLD_STATE" ]; then
    cp "$OLD_STATE" "$MODPATH/config/state.conf"
    ui_print "- Preserved previous icon style selection"
else
    cat <<'EOF' > "$MODPATH/config/state.conf"
STYLE=oneui_dark
LAST_DARK_STYLE=oneui_dark
AUTO_REFRESH_LAUNCHER=1
UNIVERSAL_DARK_ALL=1
AUTO_SYNC_NIGHT=0
EOF
    ui_print "- Default style: One UI 9 Dark + Universal 3rd-Party Auto-Dark ON"
fi

# Set permissions
set_perm_recursive "$MODPATH" 0 0 0755 0644
set_perm_recursive "$MODPATH/scripts" 0 0 0755 0755
[ -f "$MODPATH/action.sh" ] && set_perm "$MODPATH/action.sh" 0 0 0755
[ -f "$MODPATH/service.sh" ] && set_perm "$MODPATH/service.sh" 0 0 0755
[ -f "$MODPATH/uninstall.sh" ] && set_perm "$MODPATH/uninstall.sh" 0 0 0755

APK_COUNT=0
for _f in "$MODPATH/system/product/overlay/"*.apk; do
    [ -e "$_f" ] && APK_COUNT=$((APK_COUNT + 1))
done
ui_print "- Installed $APK_COUNT RRO overlay APK(s) (40 stock + 3rd-party apps)"
ui_print "- Reboot to mount overlays, then open KernelSU WebUI or tap Action!"
