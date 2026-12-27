#!/system/bin/sh
# Cleanly disable all module RRO overlays on uninstall

PREFIX="io.ksu.oneui9.darkicons"
for pkg in $(cmd overlay list --user 0 2>/dev/null | grep -o "${PREFIX}\.[a-zA-Z0-9_.]*"); do
    cmd overlay disable --user 0 "$pkg" >/dev/null 2>&1
done

am force-stop com.sec.android.app.launcher >/dev/null 2>&1
