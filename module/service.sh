#!/system/bin/sh
# Runs after boot completes: ensures Engine APK is installed, syncs Settings.Global,
# and watches System Light/Dark Mode changes to refresh One UI Home automatically
# when using iOS 27 Auto (Light <-> Dark) or Dark Mode Sync.

MODDIR=${0%/*}
STATE_FILE="$MODDIR/config/state.conf"
ENGINE_APK="$MODDIR/engine/OneUI9DarkIconsEngine.apk"

while [ "$(getprop sys.boot_completed)" != "1" ]; do
    sleep 2
done

sh "$MODDIR/scripts/apply_style.sh" --sync-only >/dev/null 2>&1

if [ -f "$ENGINE_APK" ] && ! pm list packages 2>/dev/null | grep -q "io.rayxvyy.oneui9dark"; then
    pm install -r "$ENGINE_APK" >/dev/null 2>&1
fi

(
    LAST_NIGHT=""
    while true; do
        sleep 5
        [ ! -f "$STATE_FILE" ] && continue
        AUTO_SYNC_NIGHT=0
        LAST_DARK_STYLE="ios27_dark"
        STYLE="ios27_auto"
        . "$STATE_FILE"

        NIGHT=$(settings get secure ui_night_mode 2>/dev/null | tr -d '\r\n')
        [ "$NIGHT" = "$LAST_NIGHT" ] && continue
        LAST_NIGHT="$NIGHT"

        if [ "$STYLE" = "ios27_auto" ]; then
            # Refresh One UI Home icon cache so Light <-> Dark iOS 27 icons flip live!
            sh "$MODDIR/scripts/apply_style.sh" "ios27_auto" --refresh-launcher >/dev/null 2>&1
        elif [ "$AUTO_SYNC_NIGHT" = "1" ]; then
            if [ "$NIGHT" = "2" ] && [ "$STYLE" != "$LAST_DARK_STYLE" ]; then
                sh "$MODDIR/scripts/apply_style.sh" "$LAST_DARK_STYLE" --refresh-launcher >/dev/null 2>&1
            elif [ "$NIGHT" = "1" ] && [ "$STYLE" != "stock" ]; then
                sh "$MODDIR/scripts/apply_style.sh" stock --refresh-launcher >/dev/null 2>&1
            fi
        fi
    done
) &
