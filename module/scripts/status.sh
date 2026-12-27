#!/system/bin/sh
# Outputs strict, valid JSON status for the KernelSU WebUI (v2.0.0 Vector Engine)

MODDIR=$(cd "${0%/*}/.." && pwd)
STATE_FILE="$MODDIR/config/state.conf"
SHARED_DIR="/data/local/tmp/oneui9_dark_icons"
HOOK_STATUS="$SHARED_DIR/runtime/hook_status.json"

STYLE="ios27_dark"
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

ENGINE_INSTALLED=0
if pm list packages 2>/dev/null | grep -q "io.rayxvyy.oneui9dark"; then
    ENGINE_INSTALLED=1
fi

ICON_COUNT=0
for _f in "$SHARED_DIR/icons/ios27_dark/"*.png; do
    [ -e "$_f" ] && ICON_COUNT=$((ICON_COUNT + 1))
done

HOOK_ACTIVE="false"
HOOK_HOST=""
CUSTOM_HITS=0
AUTO_HITS=0

if [ -f "$HOOK_STATUS" ]; then
    RAW_HOOK=$(cat "$HOOK_STATUS" 2>/dev/null | tr -d '\r\n')
    case "$RAW_HOOK" in
        *'"hookActive":true'*) HOOK_ACTIVE="true" ;;
    esac
    HOOK_HOST=$(printf '%s' "$RAW_HOOK" | sed -n 's/.*"host":"\([^"]*\)".*/\1/p')
    CH=$(printf '%s' "$RAW_HOOK" | sed -n 's/.*"customCount":\([0-9]*\).*/\1/p')
    AH=$(printf '%s' "$RAW_HOOK" | sed -n 's/.*"autoCount":\([0-9]*\).*/\1/p')
    [ -n "$CH" ] && CUSTOM_HITS="$CH"
    [ -n "$AH" ] && AUTO_HITS="$AH"
fi

printf '{"style":"%s","autoRefresh":%s,"universalDark":%s,"autoSyncNight":%s,"nightMode":"%s","androidRelease":"%s","api":"%s","oneui":"%s","model":"%s","engineInstalled":%s,"iconCount":%s,"hookActive":%s,"hookHost":"%s","customHits":%s,"autoHits":%s}\n' \
    "$(clean_str "$STYLE")" \
    "${AUTO_REFRESH_LAUNCHER:-1}" \
    "${UNIVERSAL_DARK_ALL:-1}" \
    "${AUTO_SYNC_NIGHT:-0}" \
    "${NIGHT_MODE:-0}" \
    "${RELEASE:-?}" \
    "${API:-?}" \
    "${ONEUI:-}" \
    "${MODEL:-Unknown}" \
    "$ENGINE_INSTALLED" \
    "$ICON_COUNT" \
    "$HOOK_ACTIVE" \
    "$(clean_str "$HOOK_HOST")" \
    "$CUSTOM_HITS" \
    "$AUTO_HITS"
