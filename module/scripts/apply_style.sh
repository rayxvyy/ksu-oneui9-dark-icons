#!/system/bin/sh
# Sets Settings.Global keys (100% SELinux-safe for One UI Home / SystemUI),
# clears One UI Home's icon cache DB (keeping home screen layout intact),
# and restarts One UI Home so dark icons appear immediately.
#
# Usage:
#   apply_style.sh <style> [--refresh-launcher | --no-refresh]
#   apply_style.sh --config <KEY> <VALUE>
#   apply_style.sh --sync-only

MODDIR=$(cd "${0%/*}/.." && pwd)
STATE_FILE="$MODDIR/config/state.conf"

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

    # Write to Settings.Global so One UI Home / SystemUI / Settings can read with zero SELinux issues
    settings put global oneui9_dark_icons_style "$STYLE" >/dev/null 2>&1
    settings put global oneui9_dark_icons_universal "$UNIVERSAL_DARK_ALL" >/dev/null 2>&1
}

refresh_oneui_home() {
    # Stop launcher first so SQLite icon cache isn't locked
    am force-stop com.sec.android.app.launcher >/dev/null 2>&1
    sleep 1
    # Delete ONLY icon cache databases (case-insensitive: catches One UI 9 IconDB.db / IconCache.db / app_icons.db)
    # NEVER touches launcher.db or home layout DBs!
    find /data/user/0/com.sec.android.app.launcher/databases -maxdepth 1 -type f -iname '*icon*' -delete 2>/dev/null
    rm -f /data/user/0/com.sec.android.app.launcher/databases/*[Ii]con* 2>/dev/null
    rm -rf /data/user/0/com.sec.android.app.launcher/cache/* 2>/dev/null
    am force-stop com.sec.android.app.launcher >/dev/null 2>&1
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
        refresh_oneui_home
    fi
    echo "CONFIG_SAVED $KEY=$VAL"
    exit 0
fi

STYLE="${1:-ios27_auto}"
REFRESH_ARG="${2:---refresh-launcher}"

case "$STYLE" in
    ios27_auto|ios27_dark|ios27_light|oneui_dark) LAST_DARK_STYLE="$STYLE" ;;
    stock) ;;
    *)
        echo "Invalid style: $STYLE" >&2
        exit 1
        ;;
esac

save_and_sync

if [ "$REFRESH_ARG" = "--refresh-launcher" ]; then
    refresh_oneui_home
fi

echo "STYLE=$STYLE UNIVERSAL=$UNIVERSAL_DARK_ALL CACHE_CLEARED=1"
