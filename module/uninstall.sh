#!/system/bin/sh
# Cleanly disable all module RRO overlays and restore theme settings on uninstall

MODDIR=${0%/*}
BACKUP_THEME="$MODDIR/config/orig_theme_packages.txt"
PREFIX="io.ksu.oneui9.darkicons"

for pkg in $(cmd overlay list --user 0 2>/dev/null | grep -o "${PREFIX}\.[a-zA-Z0-9_.]*"); do
    cmd overlay disable --user 0 "$pkg" >/dev/null 2>&1
done

if [ -f "$BACKUP_THEME" ]; then
    ORIG=$(cat "$BACKUP_THEME" 2>/dev/null)
    if [ -n "$ORIG" ] && [ "$ORIG" != "null" ]; then
        settings put secure theme_customization_overlay_packages "$ORIG" >/dev/null 2>&1
    else
        settings delete secure theme_customization_overlay_packages >/dev/null 2>&1
    fi
fi

settings put system color_palette_app_icon 0 >/dev/null 2>&1
settings put secure color_palette_app_icon 0 >/dev/null 2>&1
am force-stop com.sec.android.app.launcher >/dev/null 2>&1
