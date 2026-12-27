#!/system/bin/sh
# Runs after boot completes to restore the user's selected icon style

MODDIR=${0%/*}
STATE_FILE="$MODDIR/config/state.conf"

# Wait for Android boot completion
while [ "$(getprop sys.boot_completed)" != "1" ]; do
    sleep 2
done

# Give OverlayManagerService a moment to register /product/overlay APKs
sleep 4

STYLE="oneui_dark"
if [ -f "$STATE_FILE" ]; then
    . "$STATE_FILE"
fi

sh "$MODDIR/scripts/apply_style.sh" "$STYLE" --no-refresh >/dev/null 2>&1
