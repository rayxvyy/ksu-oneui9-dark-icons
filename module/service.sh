#!/system/bin/sh
# Runs after boot completes to restore the user's selected icon style
# and optionally auto-sync icons with System Dark Mode (like iOS).

MODDIR=${0%/*}
STATE_FILE="$MODDIR/config/state.conf"

# Wait for Android boot completion
while [ "$(getprop sys.boot_completed)" != "1" ]; do
    sleep 2
done

# Give OverlayManagerService time to register /product/overlay APKs
sleep 4

STYLE="oneui_dark"
LAST_DARK_STYLE="oneui_dark"
AUTO_SYNC_NIGHT=0
[ -f "$STATE_FILE" ] && . "$STATE_FILE"

sh "$MODDIR/scripts/apply_style.sh" "$STYLE" --no-refresh >/dev/null 2>&1

# Lightweight background daemon: if AUTO_SYNC_NIGHT=1, automatically switch
# icons to dark when System Dark Mode turns ON and stock when Light Mode turns ON.
(
    LAST_NIGHT=""
    while true; do
        sleep 6
        [ ! -f "$STATE_FILE" ] && continue
        AUTO_SYNC_NIGHT=0
        LAST_DARK_STYLE="oneui_dark"
        STYLE="oneui_dark"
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
