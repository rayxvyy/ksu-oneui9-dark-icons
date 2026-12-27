#!/system/bin/sh
# Apply style: oneui_dark | ios27_dark | stock
# Also manages Universal Auto-Dark (Android 17 / One UI 9 forced dark icons for ALL 3rd-party apps)
# and iOS-style System Dark Mode auto-sync.
#
# Usage:
#   apply_style.sh <style> [--refresh-launcher | --no-refresh]
#   apply_style.sh --config <KEY> <VALUE>

MODDIR=$(cd "${0%/*}/.." && pwd)
STATE_FILE="$MODDIR/config/state.conf"
BACKUP_THEME="$MODDIR/config/orig_theme_packages.txt"
PREFIX="io.ksu.oneui9.darkicons"

STYLE="oneui_dark"
LAST_DARK_STYLE="oneui_dark"
AUTO_REFRESH_LAUNCHER=1
UNIVERSAL_DARK_ALL=1
AUTO_SYNC_NIGHT=0
[ -f "$STATE_FILE" ] && . "$STATE_FILE"

save_state() {
    mkdir -p "$MODDIR/config"
    cat <<EOF > "$STATE_FILE"
STYLE=$STYLE
LAST_DARK_STYLE=$LAST_DARK_STYLE
AUTO_REFRESH_LAUNCHER=$AUTO_REFRESH_LAUNCHER
UNIVERSAL_DARK_ALL=$UNIVERSAL_DARK_ALL
AUTO_SYNC_NIGHT=$AUTO_SYNC_NIGHT
EOF
}

apply_universal_dark() {
    mode="$1" # on | off
    if [ "$mode" = "on" ]; then
        if [ ! -f "$BACKUP_THEME" ]; then
            settings get secure theme_customization_overlay_packages 2>/dev/null > "$BACKUP_THEME"
        fi
        # Enable Android 16/17 Auto-Themed Dark Icons + neutral obsidian palette for ALL 3rd-party apps
        if [ "$STYLE" = "ios27_dark" ]; then
            SEED_HEX="1C1C1E"
        else
            SEED_HEX="16181D"
        fi
        THEME_JSON="{\"android.theme.customization.color_source\":\"preset\",\"android.theme.customization.system_palette\":\"${SEED_HEX}\",\"android.theme.customization.accent_color\":\"${SEED_HEX}\",\"android.theme.customization.theme_style\":\"MONOCHROMATIC\",\"android.theme.customization.themed_icon\":\"true\",\"android.theme.customization.force_themed_icons\":\"true\"}"
        settings put secure theme_customization_overlay_packages "$THEME_JSON" >/dev/null 2>&1

        # Enable Samsung One UI native palette/dark icon wrapping for all 3rd-party apps
        settings put system wallpapertheme_state 1 >/dev/null 2>&1
        settings put system wallpapertheme_color_isgray 1 >/dev/null 2>&1
        settings put system color_palette_app_icon 1 >/dev/null 2>&1
        settings put secure color_palette_app_icon 1 >/dev/null 2>&1
    else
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
    fi
}

# Handle config-only update from WebUI
if [ "$1" = "--config" ]; then
    KEY="$2"
    VAL="$3"
    case "$KEY" in
        AUTO_REFRESH_LAUNCHER) AUTO_REFRESH_LAUNCHER="$VAL" ;;
        UNIVERSAL_DARK_ALL)
            UNIVERSAL_DARK_ALL="$VAL"
            if [ "$STYLE" != "stock" ]; then
                if [ "$VAL" = "1" ]; then
                    apply_universal_dark on
                else
                    apply_universal_dark off
                fi
                [ "$AUTO_REFRESH_LAUNCHER" = "1" ] && am force-stop com.sec.android.app.launcher >/dev/null 2>&1
            fi
            ;;
        AUTO_SYNC_NIGHT) AUTO_SYNC_NIGHT="$VAL" ;;
    esac
    save_state
    echo "CONFIG_SAVED $KEY=$VAL"
    exit 0
fi

STYLE="${1:-oneui_dark}"
REFRESH_ARG="${2:---refresh-launcher}"

case "$STYLE" in
    oneui_dark|ios27_dark)
        LAST_DARK_STYLE="$STYLE"
        ;;
    stock) ;;
    *)
        echo "Invalid style: $STYLE (expected: oneui_dark, ios27_dark, stock)" >&2
        exit 1
        ;;
esac

save_state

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

# Apply or revert Universal Auto-Dark for all remaining 3rd-party apps
if [ "$STYLE" != "stock" ] && [ "$UNIVERSAL_DARK_ALL" = "1" ]; then
    apply_universal_dark on
else
    apply_universal_dark off
fi

if [ "$REFRESH_ARG" = "--refresh-launcher" ]; then
    am force-stop com.sec.android.app.launcher >/dev/null 2>&1
fi

echo "STYLE=$STYLE ENABLED=$ENABLED_COUNT DISABLED=$DISABLED_COUNT UNIVERSAL=$UNIVERSAL_DARK_ALL"
