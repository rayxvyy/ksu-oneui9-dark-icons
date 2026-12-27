#!/system/bin/sh
# KernelSU Action Button: cycles iOS 27 Auto -> iOS 27 Dark -> iOS 27 Light -> One UI 9 Dark -> Stock

MODDIR=${0%/*}
STATE_FILE="$MODDIR/config/state.conf"

STYLE="stock"
AUTO_REFRESH_LAUNCHER=1
[ -f "$STATE_FILE" ] && . "$STATE_FILE"

case "$STYLE" in
    ios27_auto)  NEXT="ios27_dark";  LABEL="iOS 27 Dark" ;;
    ios27_dark)  NEXT="ios27_light"; LABEL="iOS 27 Light" ;;
    ios27_light) NEXT="oneui_dark";  LABEL="One UI 9 Dark" ;;
    oneui_dark)  NEXT="stock";       LABEL="Stock (Off)" ;;
    *)           NEXT="ios27_auto";  LABEL="iOS 27 Auto (Light + Dark)" ;;
esac

echo "Switching icon style -> $LABEL ($NEXT)..."
if [ "$AUTO_REFRESH_LAUNCHER" = "1" ]; then
    sh "$MODDIR/scripts/apply_style.sh" "$NEXT" --refresh-launcher
else
    sh "$MODDIR/scripts/apply_style.sh" "$NEXT" --no-refresh
fi
echo "Done! Active style: $LABEL"
