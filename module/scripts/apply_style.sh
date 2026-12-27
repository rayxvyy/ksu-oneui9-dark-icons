#!/system/bin/sh
# Apply one of: oneui_dark | ios27_dark | stock
# Usage: apply_style.sh <style> [--refresh-launcher | --no-refresh]

MODDIR=$(cd "${0%/*}/.." && pwd)
STATE_FILE="$MODDIR/config/state.conf"
PREFIX="io.ksu.oneui9.darkicons"

STYLE="${1:-oneui_dark}"
REFRESH_ARG="${2:---refresh-launcher}"

case "$STYLE" in
    oneui_dark|ios27_dark|stock) ;;
    *)
        echo "Invalid style: $STYLE (expected: oneui_dark, ios27_dark, stock)" >&2
        exit 1
        ;;
esac

AUTO_REFRESH_LAUNCHER=1
[ -f "$STATE_FILE" ] && . "$STATE_FILE"

mkdir -p "$MODDIR/config"
cat <<EOF > "$STATE_FILE"
STYLE=$STYLE
AUTO_REFRESH_LAUNCHER=$AUTO_REFRESH_LAUNCHER
EOF

# Discover all registered overlays belonging to this module
OVERLAYS=$(cmd overlay list --user 0 2>/dev/null | grep -o "${PREFIX}\.[a-zA-Z0-9_.]*" | sort -u)

ENABLED_COUNT=0
DISABLED_COUNT=0

for pkg in $OVERLAYS; do
    case "$pkg" in
        "${PREFIX}.${STYLE}."*)
            if [ "$STYLE" != "stock" ]; then
                cmd overlay enable --user 0 "$pkg" >/dev/null 2>&1
                cmd overlay set-priority --user 0 "$pkg" highest >/dev/null 2>&1
                ENABLED_COUNT=$((ENABLED_COUNT + 1))
            fi
            ;;
        *)
            cmd overlay disable --user 0 "$pkg" >/dev/null 2>&1
            DISABLED_COUNT=$((DISABLED_COUNT + 1))
            ;;
    esac
done

if [ "$REFRESH_ARG" = "--refresh-launcher" ]; then
    # Restart One UI Home so icon cache updates immediately without reboot
    am force-stop com.sec.android.app.launcher >/dev/null 2>&1
fi

echo "STYLE=$STYLE ENABLED=$ENABLED_COUNT DISABLED=$DISABLED_COUNT"
