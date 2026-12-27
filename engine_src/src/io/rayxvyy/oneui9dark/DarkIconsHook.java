package io.rayxvyy.oneui9dark;

import android.content.pm.ApplicationInfo;
import android.content.pm.LauncherActivityInfo;
import android.content.pm.PackageItemInfo;
import android.content.pm.PackageManager;
import android.graphics.drawable.Drawable;

import de.robv.android.xposed.IXposedHookLoadPackage;
import de.robv.android.xposed.XC_MethodHook;
import de.robv.android.xposed.XposedBridge;
import de.robv.android.xposed.XposedHelpers;
import de.robv.android.xposed.callbacks.XC_LoadPackage;

public class DarkIconsHook implements IXposedHookLoadPackage {

    private static final ThreadLocal<Boolean> IN_HOOK = new ThreadLocal<Boolean>() {
        @Override
        protected Boolean initialValue() {
            return Boolean.FALSE;
        }
    };

    @Override
    public void handleLoadPackage(final XC_LoadPackage.LoadPackageParam lpparam) {
        final String host = lpparam.packageName;
        if (!"com.sec.android.app.launcher".equals(host)
                && !"com.android.systemui".equals(host)
                && !"com.android.settings".equals(host)) {
            return;
        }

        XposedBridge.log("[OneUI9DarkIcons] Hooking " + host);

        // 1. LauncherActivityInfo.getIcon(int) & getBadgedIcon(int) — primary One UI Home path
        try {
            XC_MethodHook launcherHook = new XC_MethodHook() {
                @Override
                protected void afterHookedMethod(MethodHookParam param) {
                    if (Boolean.TRUE.equals(IN_HOOK.get())) return;
                    Object res = param.getResult();
                    if (!(res instanceof Drawable)) return;
                    try {
                        IN_HOOK.set(Boolean.TRUE);
                        LauncherActivityInfo info = (LauncherActivityInfo) param.thisObject;
                        String pkg = info.getApplicationInfo() != null ? info.getApplicationInfo().packageName : null;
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
            XposedHelpers.findAndHookMethod(LauncherActivityInfo.class, "getIcon", int.class, launcherHook);
            XposedHelpers.findAndHookMethod(LauncherActivityInfo.class, "getBadgedIcon", int.class, launcherHook);
        } catch (Throwable t) {
            XposedBridge.log(t);
        }

        // 2. PackageItemInfo.loadUnbadgedIcon(PackageManager) & loadIcon(PackageManager)
        try {
            XC_MethodHook itemHook = new XC_MethodHook() {
                @Override
                protected void afterHookedMethod(MethodHookParam param) {
                    if (Boolean.TRUE.equals(IN_HOOK.get())) return;
                    Object res = param.getResult();
                    if (!(res instanceof Drawable)) return;
                    try {
                        IN_HOOK.set(Boolean.TRUE);
                        PackageItemInfo item = (PackageItemInfo) param.thisObject;
                        String pkg = item.packageName;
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
            XposedHelpers.findAndHookMethod(PackageItemInfo.class, "loadUnbadgedIcon", PackageManager.class, itemHook);
            XposedHelpers.findAndHookMethod(PackageItemInfo.class, "loadIcon", PackageManager.class, itemHook);
        } catch (Throwable t) {
            XposedBridge.log(t);
        }

        // 3. ApplicationPackageManager.getApplicationIcon(ApplicationInfo) & (String)
        try {
            Class<?> apm = XposedHelpers.findClassIfExists("android.app.ApplicationPackageManager", lpparam.classLoader);
            if (apm != null) {
                XposedHelpers.findAndHookMethod(apm, "getApplicationIcon", ApplicationInfo.class, new XC_MethodHook() {
                    @Override
                    protected void afterHookedMethod(MethodHookParam param) {
                        if (Boolean.TRUE.equals(IN_HOOK.get())) return;
                        Object res = param.getResult();
                        if (!(res instanceof Drawable)) return;
                        try {
                            IN_HOOK.set(Boolean.TRUE);
                            ApplicationInfo ai = (ApplicationInfo) param.args[0];
                            String pkg = ai != null ? ai.packageName : null;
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
                });

                XposedHelpers.findAndHookMethod(apm, "getApplicationIcon", String.class, new XC_MethodHook() {
                    @Override
                    protected void afterHookedMethod(MethodHookParam param) {
                        if (Boolean.TRUE.equals(IN_HOOK.get())) return;
                        Object res = param.getResult();
                        if (!(res instanceof Drawable)) return;
                        try {
                            IN_HOOK.set(Boolean.TRUE);
                            String pkg = (String) param.args[0];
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
                });
            }
        } catch (Throwable t) {
            XposedBridge.log(t);
        }
    }
}
