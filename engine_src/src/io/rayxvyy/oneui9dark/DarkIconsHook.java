package io.rayxvyy.oneui9dark;

import android.content.ComponentName;
import android.content.pm.ApplicationInfo;
import android.content.pm.LauncherActivityInfo;
import android.content.pm.PackageItemInfo;
import android.graphics.drawable.Drawable;

import java.util.Set;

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

        XposedBridge.log("[OneUI9DarkIcons] Hooking " + host + " (v2.2.0)");
        int hooked = 0;

        // 1. LauncherActivityInfo: AOSP + Samsung One UI tray icon methods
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
        hooked += safeHookAll(LauncherActivityInfo.class, "getIcon", launcherHook);
        hooked += safeHookAll(LauncherActivityInfo.class, "getBadgedIcon", launcherHook);
        hooked += safeHookAll(LauncherActivityInfo.class, "semGetBadgedIconForIconTray", launcherHook);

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
        hooked += safeHookAll(PackageItemInfo.class, "loadUnbadgedIcon", itemHook);
        hooked += safeHookAll(PackageItemInfo.class, "loadIcon", itemHook);

        // 3. ApplicationPackageManager: universal getDrawable(pkg, appInfo.icon, appInfo) + icon methods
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
            hooked += safeHookAll(apm, "getApplicationIcon", apmHook);
            hooked += safeHookAll(apm, "getActivityIcon", apmHook);
            hooked += safeHookAll(apm, "semGetActivityIconForIconTray", apmHook);
            hooked += safeHookAll(apm, "semGetApplicationIconForIconTray", apmHook);

            // Universal funnel: ApplicationPackageManager.getDrawable(String packageName, int resid, ApplicationInfo appInfo)
            XC_MethodHook getDrawableHook = new XC_MethodHook() {
                @Override
                protected void afterHookedMethod(MethodHookParam param) {
                    if (Boolean.TRUE.equals(IN_HOOK.get())) return;
                    Object res = param.getResult();
                    if (!(res instanceof Drawable)) return;
                    if (param.args == null || param.args.length < 3) return;
                    if (!(param.args[0] instanceof String) || !(param.args[1] instanceof Integer) || !(param.args[2] instanceof ApplicationInfo)) {
                        return;
                    }
                    String pkg = (String) param.args[0];
                    int resid = (Integer) param.args[1];
                    ApplicationInfo ai = (ApplicationInfo) param.args[2];
                    if (resid == 0 || (resid != ai.icon && resid != ai.logo)) {
                        return;
                    }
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
            hooked += safeHookAll(apm, "getDrawable", getDrawableHook);
        }

        // 4. Samsung SemAppIconSolution (used by One UI Home / HoneySpace icon tray)
        Class<?> semIcon = XposedHelpers.findClassIfExists("android.app.SemAppIconSolution", lpparam.classLoader);
        if (semIcon != null) {
            XC_MethodHook semHook = new XC_MethodHook() {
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
            hooked += safeHookAll(semIcon, "getThemeIconWithBG", semHook);
            hooked += safeHookAll(semIcon, "getAppIconFromTheme", semHook);
            hooked += safeHookAll(semIcon, "applyPrimaryColorToIcon", semHook);
        }

        XposedBridge.log("[OneUI9DarkIcons] Hooked " + host + " cleanly! methods=" + hooked);
    }

    private static int safeHookAll(Class<?> cls, String methodName, XC_MethodHook hook) {
        try {
            Set<XC_MethodHook.Unhook> set = XposedBridge.hookAllMethods(cls, methodName, hook);
            return set != null ? set.size() : 0;
        } catch (Throwable t) {
            XposedBridge.log("[OneUI9DarkIcons] skip " + cls.getSimpleName() + "." + methodName + ": " + t);
            return 0;
        }
    }

    private static String extractPackageFromArgs(Object[] args) {
        if (args == null) return null;
        for (Object arg : args) {
            if (arg instanceof String) {
                String s = (String) arg;
                if (s.contains(".")) return s;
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
