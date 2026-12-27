#!/system/bin/sh
# KernelSU / APatch installer for One UI 9 & iOS 27 Dark Icons v2.0.0

ui_print "========================================="
ui_print "  One UI 9 & iOS 27 Dark Icons v2.0.0"
ui_print "  All-Apps Runtime Engine · by rayxvyy"
ui_print "========================================="

API=$(getprop ro.build.version.sdk)
ONEUI_VER=$(getprop ro.build.version.oneui)
BRAND=$(getprop ro.product.brand)

ui_print "- Android SDK: ${API:-unknown}"
ui_print "- Device Brand: ${BRAND:-unknown}"
[ -n "$ONEUI_VER" ] && ui_print "- One UI Version: $ONEUI_VER"

mkdir -p "$MODPATH/config"
OLD_STATE="/data/adb/modules/oneui9_dark_icons/config/state.conf"
if [ -f "$OLD_STATE" ]; then
    cp "$OLD_STATE" "$MODPATH/config/state.conf"
    ui_print "- Preserved previous icon style selection"
else
    cat <<'EOF' > "$MODPATH/config/state.conf"
STYLE=ios27_dark
LAST_DARK_STYLE=ios27_dark
AUTO_REFRESH_LAUNCHER=1
UNIVERSAL_DARK_ALL=1
AUTO_SYNC_NIGHT=0
EOF
    ui_print "- Default style: iOS 27 Dark + All-Apps Auto-Dark ON"
fi

# Set permissions
set_perm_recursive "$MODPATH" 0 0 0755 0644
set_perm_recursive "$MODPATH/scripts" 0 0 0755 0755
[ -f "$MODPATH/action.sh" ] && set_perm "$MODPATH/action.sh" 0 0 0755
[ -f "$MODPATH/service.sh" ] && set_perm "$MODPATH/service.sh" 0 0 0755
[ -f "$MODPATH/uninstall.sh" ] && set_perm "$MODPATH/uninstall.sh" 0 0 0755

# Install bundled Vector/Xposed Dark Icon Engine APK (auto-replaces on signature mismatch)
ENGINE_APK="$MODPATH/engine/OneUI9DarkIconsEngine.apk"
if [ -f "$ENGINE_APK" ]; then
    ui_print "- Installing Dark Icon Engine APK for Vector/LSPosed..."
    if pm install -r -g "$ENGINE_APK" >/dev/null 2>&1 || pm install -r "$ENGINE_APK" >/dev/null 2>&1; then
        ui_print "- Engine APK installed! (io.rayxvyy.oneui9dark)"
    else
        ui_print "- Updating Engine APK (replacing previous signature)..."
        pm uninstall io.rayxvyy.oneui9dark >/dev/null 2>&1
        if pm install "$ENGINE_APK" >/dev/null 2>&1; then
            ui_print "- Engine APK updated! Re-enable it in Vector Manager."
        else
            ui_print "! Note: pm install will complete automatically on next boot."
        fi
    fi
fi

ui_print " "
ui_print "NEXT STEP AFTER REBOOT:"
ui_print "1. Open Vector Manager -> Modules"
ui_print "2. Enable 'One UI 9 & iOS 27 Dark Icons Engine'"
ui_print "   (One UI Home, SystemUI & Settings are pre-selected)"
ui_print "3. Open KernelSU WebUI -> pick iOS 27 Dark or One UI 9 Dark!"
