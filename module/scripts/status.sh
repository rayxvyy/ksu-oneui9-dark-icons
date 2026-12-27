#!/system/bin/sh
# Outputs strict, valid JSON status for the KernelSU WebUI

MODDIR=$(cd "${0%/*}/.." && pwd)
STATE_FILE="$MODDIR/config/state.conf"
PREFIX="io.ksu.oneui9.darkicons"

STYLE="oneui_dark"
AUTO_REFRESH_LAUNCHER=1
UNIVERSAL_DARK_ALL=1
AUTO_SYNC_NIGHT=0
[ -f "$STATE_FILE" ] && . "$STATE_FILE"

clean_str() {
    printf '%s' "$1" | tr -d '\r\n"\\'
}

API=$(clean_str "$(getprop ro.build.version.sdk 2>/dev/null)")
RELEASE=$(clean_str "$(getprop ro.build.version.release 2>/dev/null)")
ONEUI=$(clean_str "$(getprop ro.build.version.oneui 2>/dev/null)")
MODEL=$(clean_str "$(getprop ro.product.model 2>/dev/null)")
NIGHT_MODE=$(clean_str "$(settings get secure ui_night_mode 2>/dev/null)")

APK_COUNT=0
for _f in "$MODDIR/system/product/overlay/"*.apk; do
    [ -e "$_f" ] && APK_COUNT=$((APK_COUNT + 1))
done

RAW_LIST=$(cmd overlay list --user 0 2>/dev/null | grep "$PREFIX" 2>/dev/null)

ACTIVE_COUNT=0
TOTAL_REGISTERED=0
ITEMS=""
FIRST=1

if [ -n "$RAW_LIST" ]; then
    OLD_IFS="$IFS"
    IFS='
'
    for line in $RAW_LIST; do
        # Trim leading/trailing whitespace
        trimmed=$(printf '%s' "$line" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')
        [ -z "$trimmed" ] && continue

        case "$trimmed" in
            "[x] "*)
                ST="enabled"
                PKG="${trimmed#\[x\] }"
                ACTIVE_COUNT=$((ACTIVE_COUNT + 1))
                ;;
            "[ ] "*)
                ST="disabled"
                PKG="${trimmed#\[ \] }"
                ;;
            "--- "*)
                ST="unavailable"
                PKG="${trimmed#--- }"
                ;;
            *)
                continue
                ;;
        esac

        PKG=$(clean_str "$PKG")
        [ -z "$PKG" ] && continue
        TOTAL_REGISTERED=$((TOTAL_REGISTERED + 1))

        if [ "$FIRST" -eq 0 ]; then
            ITEMS="${ITEMS},"
        fi
        FIRST=0
        ITEMS="${ITEMS}{\"pkg\":\"${PKG}\",\"state\":\"${ST}\"}"
    done
    IFS="$OLD_IFS"
fi

printf '{"style":"%s","autoRefresh":%s,"universalDark":%s,"autoSyncNight":%s,"nightMode":"%s","androidRelease":"%s","api":"%s","oneui":"%s","model":"%s","apkCount":%s,"registeredCount":%s,"activeCount":%s,"overlays":[%s]}\n' \
    "$(clean_str "$STYLE")" \
    "${AUTO_REFRESH_LAUNCHER:-1}" \
    "${UNIVERSAL_DARK_ALL:-1}" \
    "${AUTO_SYNC_NIGHT:-0}" \
    "${NIGHT_MODE:-0}" \
    "${RELEASE:-?}" \
    "${API:-?}" \
    "${ONEUI:-}" \
    "${MODEL:-Unknown}" \
    "$APK_COUNT" \
    "$TOTAL_REGISTERED" \
    "$ACTIVE_COUNT" \
    "$ITEMS"
