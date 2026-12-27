package io.rayxvyy.oneui9dark;

import android.content.ComponentName;
import android.content.pm.ApplicationInfo;
import android.content.pm.LauncherActivityInfo;
import android.content.pm.PackageItemInfo;
import android.graphics.drawable.Drawable;

import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.IXposedHookZygoteInit;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.XposedHelpers;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

public class DarkIconsHook implements IXposedHookZygoteInit, IXposedHookLoadPackage {

    private static final ThreadLocal<Boolean> IN_HOOK = new ThreadLocal<Boolean>() {
        @Override
        protected Boolean initialValue() {
            return Boolean.FALSE;
        }
    };

    @Override
    public void initZygote(StartupParam startupParam) {
        if (startupParam != null && startupParam.modulePath != null) {
            DarkIconTransformer.setModuleApkPath(startupParam.modulePath);
        }
    }

    @Override
    public void handleLoadPackage(final XC_LoadPackage.LoadPackageParam lpparam) {
        final String host = lpparam.packageName;
        if (!"com.sec.android.app.launcher".equals(host)
                && !"com.android.systemui".equals(host)
                && !"com.android.settings".equals(host)) {
            return;
        }

        XposedBridge.log("[OneUI9DarkIcons] Hooking " + host + " (v2.1.0)");

        // 1. LauncherActivityInfo: AOSP + Samsung One UI semGetBadgedIconForIconTray
        XC_MethodHook launcherHook = new XC_MethodHook() {
            @Override
            protected void afterHookedMethod(MethodHookParam param) {
                if (Boolean.TRUE.equals(IN_HOOK.get())) return;
                Object res = param.getResult();
                if (!(res instanceof Drawable)) return;
                try {
                    IN_HOOK.set(Boolean.TRUE);
                    LauncherActivityInfo info = (LauncherActivityInfo) param.thisObject;
                    String pkg = (info != null && info.getApplicationInfo() != null)
                            ? info.getApplicationInfo().packageName : null;
                    Drawable out = DarkIconTransformer.transform(pkg, (Drawable) res, host);
                    if (out != null && out != res) {
                        param.setResult(out);
                    }
                } catch (Throwable t) {
                    XposedBridge.log(t);
                } finally {
                    IN_HOOK.set(Boolean.FALSE);
                }
            }
        };
        safeHookAll(LauncherActivityInfo.class, "getIcon", launcherHook);
        safeHookAll(LauncherActivityInfo.class, "getBadgedIcon", launcherHook);
        safeHookAll(LauncherActivityInfo.class, "semGetBadgedIconForIconTray", launcherHook);

        // 2. PackageItemInfo: loadUnbadgedIcon & loadIcon
        XC_MethodHook itemHook = new XC_MethodHook() {
            @Override
            protected void afterHookedMethod(MethodHookParam param) {
                if (Boolean.TRUE.equals(IN_HOOK.get())) return;
                Object res = param.getResult();
                if (!(res instanceof Drawable)) return;
                try {
                    IN_HOOK.set(Boolean.TRUE);
                    PackageItemInfo item = (PackageItemInfo) param.thisObject;
                    String pkg = item != null ? item.packageName : null;
                    Drawable out = DarkIconTransformer.transform(pkg, (Drawable) res, host);
                    if (out != null && out != res) {
                        param.setResult(out);
                    }
                } catch (Throwable t) {
                    XposedBridge.log(t);
                } finally {
                    IN_HOOK.set(Boolean.FALSE);
                }
            }
        };
        safeHookAll(PackageItemInfo.class, "loadUnbadgedIcon", itemHook);
        safeHookAll(PackageItemInfo.class, "loadIcon", itemHook);

        // 3. ApplicationPackageManager: AOSP + Samsung One UI semGet*IconForIconTray
        Class<?> apm = XposedHelpers.findClassIfExists("android.app.ApplicationPackageManager", lpparam.classLoader);
        if (apm != null) {
            XC_MethodHook apmHook = new XC_MethodHook() {
                @Override
                protected void afterHookedMethod(MethodHookParam param) {
                    if (Boolean.TRUE.equals(IN_HOOK.get())) return;
                    Object res = param.getResult();
                    if (!(res instanceof Drawable)) return;
                    String pkg = extractPackageFromArgs(param.args);
                    if (pkg == null) return;
                    try {
                        IN_HOOK.set(Boolean.TRUE);
                        Drawable out = DarkIconTransformer.transform(pkg, (Drawable) res, host);
                        if (out != null && out != res) {
                            param.setResult(out);
                        }
                    } catch (Throwable t) {
                        XposedBridge.log(t);
                    } finally {
                        IN_HOOK.set(Boolean.FALSE);
                    }
                }
            };
            safeHookAll(apm, "getApplicationIcon", apmHook);
            safeHookAll(apm, "getActivityIcon", apmHook);
            safeHookAll(apm, "semGetActivityIconForIconTray", apmHook);
            safeHookAll(apm, "semGetApplicationIconForIconTray", apmHook);
        }

        XposedBridge.log("[OneUI9DarkIcons] Hooked " + host + " cleanly!");
    }

    private static void safeHookAll(Class<?> cls, String methodName, XC_MethodHook hook) {
        try {
            XposedBridge.hookAllMethods(cls, methodName, hook);
        } catch (Throwable t) {
            XposedBridge.log("[OneUI9DarkIcons] skip " + cls.getSimpleName() + "." + methodName + ": " + t);
        }
    }

    private static String extractPackageFromArgs(Object[] args) {
        if (args == null) return null;
        for (Object arg : args) {
            if (arg instanceof String) {
                return (String) arg;
            }
            if (arg instanceof ApplicationInfo) {
                return ((ApplicationInfo) arg).packageName;
            }
            if (arg instanceof ComponentName) {
                return ((ComponentName) arg).getPackageName();
            }
            if (arg instanceof PackageItemInfo) {
                return ((PackageItemInfo) arg).packageName;
            }
        }
        return null;
    }
}
