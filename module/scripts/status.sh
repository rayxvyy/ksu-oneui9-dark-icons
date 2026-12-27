#!/system/bin/sh
# Outputs compact JSON status for the KernelSU WebUI

MODDIR=$(cd "${0%/*}/.." && pwd)
STATE_FILE="$MODDIR/config/state.conf"
PREFIX="io.ksu.oneui9.darkicons"

STYLE="oneui_dark"
AUTO_REFRESH_LAUNCHER=1
[ -f "$STATE_FILE" ] && . "$STATE_FILE"

API=$(getprop ro.build.version.sdk)
RELEASE=$(getprop ro.build.version.release)
ONEUI=$(getprop ro.build.version.oneui)
MODEL=$(getprop ro.product.model)

APK_COUNT=$(ls "$MODDIR/system/product/overlay/"*.apk 2>/dev/null | wc -l | tr -d ' ')
RAW_LIST=$(cmd overlay list --user 0 2>/dev/null | grep "$PREFIX" || true)

ACTIVE_COUNT=$(printf '%s\n' "$RAW_LIST" | grep -c '^\[x\]' 2>/dev/null || echo 0)
TOTAL_REGISTERED=$(printf '%s\n' "$RAW_LIST" | grep -c "$PREFIX" 2>/dev/null || echo 0)

# Build JSON array of registered overlay entries
ITEMS=""
FIRST=1
for line in $(printf '%s\n' "$RAW_LIST" | tr ' ' '|'); do
    STATE_TAG=$(echo "$line" | cut -d'|' -f1)
    PKG=$(echo "$line" | cut -d'|' -f2)
    [ -z "$PKG" ] && continue
    case "$STATE_TAG" in
        "[x]") ST="enabled" ;;
        "[ ]") ST="disabled" ;;
        *)     ST="unavailable" ;;
    esac
    if [ "$FIRST" -eq 0 ]; then
        ITEMS="${ITEMS},"
    fi
    FIRST=0
    ITEMS="${ITEMS}{\"pkg\":\"${PKG}\",\"state\":\"${ST}\"}"
done

printf '{"style":"%s","autoRefresh":%s,"androidRelease":"%s","api":"%s","oneui":"%s","model":"%s","apkCount":%s,"registeredCount":%s,"activeCount":%s,"overlays":[%s]}\n' \
    "$STYLE" "${AUTO_REFRESH_LAUNCHER:-1}" "${RELEASE:-?}" "${API:-?}" "${ONEUI:-?}" "${MODEL:-Unknown}" \
    "${APK_COUNT:-0}" "${TOTAL_REGISTERED:-0}" "${ACTIVE_COUNT:-0}" "$ITEMS"
