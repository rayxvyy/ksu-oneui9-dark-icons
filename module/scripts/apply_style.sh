#!/system/bin/sh
# Syncs config & high-res icons into /data/local/tmp/oneui9_dark_icons (world-readable
# by One UI Home / SystemUI) and refreshes One UI Home so changes take effect immediately.
#
# Usage:
#   apply_style.sh <style> [--refresh-launcher | --no-refresh]
#   apply_style.sh --config <KEY> <VALUE>
#   apply_style.sh --sync-only

MODDIR=$(cd "${0%/*}/.." && pwd)
STATE_FILE="$MODDIR/config/state.conf"
SHARED_DIR="/data/local/tmp/oneui9_dark_icons"

STYLE="ios27_dark"
LAST_DARK_STYLE="ios27_dark"
AUTO_REFRESH_LAUNCHER=1
UNIVERSAL_DARK_ALL=1
AUTO_SYNC_NIGHT=0
[ -f "$STATE_FILE" ] && . "$STATE_FILE"

save_and_sync() {
    mkdir -p "$MODDIR/config"
    cat <<EOF > "$STATE_FILE"
STYLE=$STYLE
LAST_DARK_STYLE=$LAST_DARK_STYLE
AUTO_REFRESH_LAUNCHER=$AUTO_REFRESH_LAUNCHER
UNIVERSAL_DARK_ALL=$UNIVERSAL_DARK_ALL
AUTO_SYNC_NIGHT=$AUTO_SYNC_NIGHT
EOF

    # Prepare world-readable mirror for One UI Home & SystemUI
    mkdir -p "$SHARED_DIR/icons/oneui_dark" "$SHARED_DIR/icons/ios27_dark" "$SHARED_DIR/runtime"
    cp "$STATE_FILE" "$SHARED_DIR/state.conf"

    if [ -d "$MODDIR/icons/oneui_dark" ]; then
        cp -f "$MODDIR/icons/oneui_dark/"*.png "$SHARED_DIR/icons/oneui_dark/" 2>/dev/null
    fi
    if [ -d "$MODDIR/icons/ios27_dark" ]; then
        cp -f "$MODDIR/icons/ios27_dark/"*.png "$SHARED_DIR/icons/ios27_dark/" 2>/dev/null
    fi

    chmod 0755 "$SHARED_DIR" "$SHARED_DIR/icons" "$SHARED_DIR/icons/oneui_dark" "$SHARED_DIR/icons/ios27_dark" 2>/dev/null
    chmod 0644 "$SHARED_DIR/state.conf" "$SHARED_DIR/icons/oneui_dark/"*.png "$SHARED_DIR/icons/ios27_dark/"*.png 2>/dev/null
    chmod 0777 "$SHARED_DIR/runtime" 2>/dev/null
    # Ensure SELinux context allows app processes to read /data/local/tmp/oneui9_dark_icons
    chcon -R u:object_r:shell_data_file:s0 "$SHARED_DIR" 2>/dev/null || true
}

if [ "$1" = "--sync-only" ]; then
    save_and_sync
    echo "SYNCED STYLE=$STYLE"
    exit 0
fi

if [ "$1" = "--config" ]; then
    KEY="$2"
    VAL="$3"
    case "$KEY" in
        AUTO_REFRESH_LAUNCHER) AUTO_REFRESH_LAUNCHER="$VAL" ;;
        UNIVERSAL_DARK_ALL) UNIVERSAL_DARK_ALL="$VAL" ;;
        AUTO_SYNC_NIGHT) AUTO_SYNC_NIGHT="$VAL" ;;
    esac
    save_and_sync
    if [ "$KEY" = "UNIVERSAL_DARK_ALL" ] && [ "$AUTO_REFRESH_LAUNCHER" = "1" ]; then
        am force-stop com.sec.android.app.launcher >/dev/null 2>&1
    fi
    echo "CONFIG_SAVED $KEY=$VAL"
    exit 0
fi

STYLE="${1:-ios27_dark}"
REFRESH_ARG="${2:---refresh-launcher}"

case "$STYLE" in
    oneui_dark|ios27_dark) LAST_DARK_STYLE="$STYLE" ;;
    stock) ;;
    *)
        echo "Invalid style: $STYLE" >&2
        exit 1
        ;;
esac

save_and_sync

if [ "$REFRESH_ARG" = "--refresh-launcher" ]; then
    # Clear One UI Home launcher cache & restart it so new icons appear immediately
    am force-stop com.sec.android.app.launcher >/dev/null 2>&1
fi

ICON_COUNT=0
for _f in "$SHARED_DIR/icons/$STYLE/"*.png; do
    [ -e "$_f" ] && ICON_COUNT=$((ICON_COUNT + 1))
done

echo "STYLE=$STYLE ICONS=$ICON_COUNT UNIVERSAL=$UNIVERSAL_DARK_ALL"
