#!/system/bin/sh
# Outputs strict, valid JSON status for the KernelSU WebUI (v2.2.0 Vector Engine)

MODDIR=$(cd "${0%/*}/.." && pwd)
STATE_FILE="$MODDIR/config/state.conf"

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

HOOK_ACTIVE="false"
HOOK_HOST=""
CUSTOM_HITS=0
AUTO_HITS=0

# Check Vector / LSPosed module logs directly as root, plus logcat fallback
LOG_CONTENT=""
for lf in /data/adb/lspd/log/modules_*.log /data/adb/lspd/log/all_*.log /data/adb/vector/log/modules_*.log /data/adb/vector/log/all_*.log; do
    [ -f "$lf" ] && LOG_CONTENT="$lf"
done

if [ -n "$LOG_CONTENT" ]; then
    LAST_LINE=$(grep '\[OneUI9DarkIcons\]' "$LOG_CONTENT" 2>/dev/null | tail -n 1)
    ACTIVE_LINE=$(grep '\[OneUI9DarkIcons\] ACTIVE' "$LOG_CONTENT" 2>/dev/null | tail -n 1)
else
    LAST_LINE=$(logcat -d -t 500 2>/dev/null | grep '\[OneUI9DarkIcons\]' | tail -n 1)
    ACTIVE_LINE=$(logcat -d -t 500 2>/dev/null | grep '\[OneUI9DarkIcons\] ACTIVE' | tail -n 1)
fi

case "$LAST_LINE" in
    *"ACTIVE"*|*"Hooked"*)
        HOOK_ACTIVE="true"
        ;;
esac

if [ "$HOOK_ACTIVE" = "true" ]; then
    if [ -n "$ACTIVE_LINE" ]; then
        HOOK_HOST=$(printf '%s' "$ACTIVE_LINE" | sed -n 's/.*host=\([^ ]*\).*/\1/p')
        CH=$(printf '%s' "$ACTIVE_LINE" | sed -n 's/.*custom=\([0-9]*\).*/\1/p')
        AH=$(printf '%s' "$ACTIVE_LINE" | sed -n 's/.*auto=\([0-9]*\).*/\1/p')
        [ -n "$CH" ] && CUSTOM_HITS="$CH"
        [ -n "$AH" ] && AUTO_HITS="$AH"
    else
        HOOK_HOST="com.sec.android.app.launcher"
    fi
fi

printf '{"style":"%s","autoRefresh":%s,"universalDark":%s,"autoSyncNight":%s,"nightMode":"%s","androidRelease":"%s","api":"%s","oneui":"%s","model":"%s","engineInstalled":%s,"iconCount":40,"hookActive":%s,"hookHost":"%s","customHits":%s,"autoHits":%s}\n' \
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
    "$HOOK_ACTIVE" \
    "$(clean_str "$HOOK_HOST")" \
    "$CUSTOM_HITS" \
    "$AUTO_HITS"
