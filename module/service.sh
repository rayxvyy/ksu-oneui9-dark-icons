#!/system/bin/sh
# Runs after boot completes: ensures Engine APK is installed, syncs shared icons,
# and optionally auto-syncs icons with System Dark Mode (like iOS).

MODDIR=${0%/*}
STATE_FILE="$MODDIR/config/state.conf"
ENGINE_APK="$MODDIR/engine/OneUI9DarkIconsEngine.apk"

while [ "$(getprop sys.boot_completed)" != "1" ]; do
    sleep 2
done

# Sync config and 256x256 PNGs to /data/local/tmp/oneui9_dark_icons
sh "$MODDIR/scripts/apply_style.sh" --sync-only >/dev/null 2>&1

# Ensure Engine APK is installed if flashed before pm was ready
if [ -f "$ENGINE_APK" ] && ! pm list packages 2>/dev/null | grep -q "io.rayxvyy.oneui9dark"; then
    pm install -r "$ENGINE_APK" >/dev/null 2>&1
fi

# Lightweight iOS-style System Dark Mode auto-sync daemon
(
    LAST_NIGHT=""
    while true; do
        sleep 5
        [ ! -f "$STATE_FILE" ] && continue
        AUTO_SYNC_NIGHT=0
        LAST_DARK_STYLE="ios27_dark"
        STYLE="ios27_dark"
        . "$STATE_FILE"
        [ "$AUTO_SYNC_NIGHT" != "1" ] && continue

        NIGHT=$(settings get secure ui_night_mode 2>/dev/null | tr -d '\r\n')
        [ "$NIGHT" = "$LAST_NIGHT" ] && continue
        LAST_NIGHT="$NIGHT"

        if [ "$NIGHT" = "2" ]; then
            if [ "$STYLE" != "$LAST_DARK_STYLE" ]; then
                sh "$MODDIR/scripts/apply_style.sh" "$LAST_DARK_STYLE" --refresh-launcher >/dev/null 2>&1
            fi
        elif [ "$NIGHT" = "1" ]; then
            if [ "$STYLE" != "stock" ]; then
                sh "$MODDIR/scripts/apply_style.sh" stock --refresh-launcher >/dev/null 2>&1
            fi
        fi
    done
) &
