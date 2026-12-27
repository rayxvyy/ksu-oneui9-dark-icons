package io.rayxvyy.oneui9dark;

import android.app.Application;
import android.content.ContentResolver;
import android.content.res.Resources;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.ColorMatrix;
import android.graphics.ColorMatrixColorFilter;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.drawable.AdaptiveIconDrawable;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.Drawable;
import android.provider.Settings;
import android.util.LruCache;

import java.io.InputStream;
import java.lang.reflect.Method;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

import de.robv.android.xposed.XposedBridge;

public final class DarkIconTransformer {
    private static final String KEY_STYLE = "oneui9_dark_icons_style";
    private static final String KEY_UNIVERSAL = "oneui9_dark_icons_universal";
    private static final int SIZE = 256;

    private static volatile String moduleApkPath = null;
    private static volatile String cachedStyle = "ios27_dark";
    private static volatile boolean cachedUniversal = true;
    private static volatile long lastConfigReadMs = 0L;
    private static volatile long lastLogMs = 0L;

    private static final LruCache<String, Bitmap> ICON_CACHE = new LruCache<String, Bitmap>(200);
    private static final AtomicInteger CUSTOM_HITS = new AtomicInteger(0);
    private static final AtomicInteger AUTO_HITS = new AtomicInteger(0);

    private DarkIconTransformer() {}

    public static void setModuleApkPath(String path) {
        moduleApkPath = path;
    }

    private static ContentResolver getResolver() {
        try {
            Class<?> at = Class.forName("android.app.ActivityThread");
            Method m = at.getDeclaredMethod("currentApplication");
            Application app = (Application) m.invoke(null);
            if (app != null) {
                return app.getContentResolver();
            }
        } catch (Throwable ignored) {}
        return null;
    }

    public static void refreshConfigIfNeeded() {
        long now = System.currentTimeMillis();
        if (now - lastConfigReadMs < 2000L) {
            return;
        }
        lastConfigReadMs = now;

        ContentResolver cr = getResolver();
        if (cr == null) return;

        try {
            String s = Settings.Global.getString(cr, KEY_STYLE);
            String u = Settings.Global.getString(cr, KEY_UNIVERSAL);
            String newStyle = (s != null && !s.isEmpty()) ? s : cachedStyle;
            boolean newUniversal = (u == null) ? cachedUniversal : "1".equals(u);

            if (!newStyle.equals(cachedStyle) || newUniversal != cachedUniversal) {
                cachedStyle = newStyle;
                cachedUniversal = newUniversal;
                ICON_CACHE.evictAll();
            }
        } catch (Throwable ignored) {}
    }

    public static Drawable transform(String packageName, Drawable original, String hostProcess) {
        if (packageName == null || packageName.isEmpty() || original == null) {
            return original;
        }
        refreshConfigIfNeeded();
        String style = cachedStyle;
        if ("stock".equals(style)) {
            return original;
        }

        String cacheKey = style + ":" + packageName;
        Bitmap cached = ICON_CACHE.get(cacheKey);
        if (cached != null && !cached.isRecycled()) {
            logStatsThrottled(hostProcess, style);
            return new BitmapDrawable(Resources.getSystem(), cached);
        }

        // 1. Load custom 256x256 PNG directly from our module APK assets (100% SELinux-safe)
        Bitmap customBmp = loadBundledPng(style, packageName);
        if (customBmp != null) {
            ICON_CACHE.put(cacheKey, customBmp);
            CUSTOM_HITS.incrementAndGet();
            logStatsThrottled(hostProcess, style);
            return new BitmapDrawable(Resources.getSystem(), customBmp);
        }

        // 2. Real-Time iOS-Style Auto-Dark for EVERY OTHER 3rd-party app
        if (!cachedUniversal) {
            return original;
        }

        try {
            Bitmap autoBmp = autoDarken(original, "ios27_dark".equals(style));
            if (autoBmp != null) {
                ICON_CACHE.put(cacheKey, autoBmp);
                AUTO_HITS.incrementAndGet();
                logStatsThrottled(hostProcess, style);
                return new BitmapDrawable(Resources.getSystem(), autoBmp);
            }
        } catch (Throwable ignored) {}

        return original;
    }

    private static Bitmap loadBundledPng(String style, String packageName) {
        String apk = moduleApkPath;
        if (apk == null || apk.isEmpty()) return null;
        String entryName = "assets/icons/" + style + "/" + packageName + ".png";
        try (ZipFile zf = new ZipFile(apk)) {
            ZipEntry entry = zf.getEntry(entryName);
            if (entry == null) return null;
            try (InputStream is = zf.getInputStream(entry)) {
                return BitmapFactory.decodeStream(is);
            }
        } catch (Throwable ignored) {
            return null;
        }
    }

    private static Bitmap autoDarken(Drawable original, boolean isIos) {
        Bitmap out = Bitmap.createBitmap(SIZE, SIZE, Bitmap.Config.ARGB_8888);
        Canvas canvas = new Canvas(out);

        float inset = 8f;
        float radius = isIos ? 58f : 74f;
        RectF rect = new RectF(inset, inset, SIZE - inset, SIZE - inset);
        Path clipPath = new Path();
        clipPath.addRoundRect(rect, radius, radius, Path.Direction.CW);

        int save = canvas.save();
        canvas.clipPath(clipPath);

        Paint bgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        int topColor = isIos ? Color.parseColor("#25252B") : Color.parseColor("#1E232E");
        int botColor = isIos ? Color.parseColor("#0B0B0F") : Color.parseColor("#111319");
        bgPaint.setShader(new LinearGradient(0, inset, 0, SIZE - inset, topColor, botColor, Shader.TileMode.CLAMP));
        canvas.drawRect(rect, bgPaint);

        if (isIos) {
            Paint glassPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
            glassPaint.setShader(new LinearGradient(
                    0, inset, 0, SIZE * 0.52f,
                    Color.argb(26, 255, 255, 255),
                    Color.argb(0, 255, 255, 255),
                    Shader.TileMode.CLAMP
            ));
            canvas.drawRect(rect.left, rect.top, rect.right, SIZE * 0.52f, glassPaint);
        }

        Bitmap fgBmp = extractForeground(original);
        if (fgBmp != null) {
            boolean tooDark = isForegroundTooDark(fgBmp);
            Paint fgPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
            if (tooDark) {
                ColorMatrix invert = new ColorMatrix(new float[]{
                        -0.92f, 0f, 0f, 0f, 248f,
                        0f, -0.92f, 0f, 0f, 248f,
                        0f, 0f, -0.92f, 0f, 248f,
                        0f, 0f, 0f, 1f, 0f
                });
                fgPaint.setColorFilter(new ColorMatrixColorFilter(invert));
            } else {
                ColorMatrix sat = new ColorMatrix();
                sat.setSaturation(1.16f);
                fgPaint.setColorFilter(new ColorMatrixColorFilter(sat));
            }

            float pad = (original instanceof AdaptiveIconDrawable) ? 0f : SIZE * 0.16f;
            RectF dst = new RectF(pad, pad, SIZE - pad, SIZE - pad);
            canvas.drawBitmap(fgBmp, null, dst, fgPaint);
            fgBmp.recycle();
        }

        canvas.restoreToCount(save);

        Paint rimPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        rimPaint.setStyle(Paint.Style.STROKE);
        rimPaint.setStrokeWidth(2.5f);
        rimPaint.setColor(isIos ? Color.argb(46, 255, 255, 255) : Color.argb(34, 180, 200, 240));
        canvas.drawRoundRect(rect, radius, radius, rimPaint);

        return out;
    }

    private static Bitmap extractForeground(Drawable original) {
        Bitmap bmp = Bitmap.createBitmap(SIZE, SIZE, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(bmp);

        if (original instanceof AdaptiveIconDrawable) {
            Drawable fg = ((AdaptiveIconDrawable) original).getForeground();
            if (fg != null) {
                Drawable copy = fg.getConstantState() != null ? fg.getConstantState().newDrawable().mutate() : fg;
                copy.setBounds(0, 0, SIZE, SIZE);
                copy.draw(c);
                return bmp;
            }
        }

        Drawable copy = original.getConstantState() != null ? original.getConstantState().newDrawable().mutate() : original;
        copy.setBounds(0, 0, SIZE, SIZE);
        copy.draw(c);

        if (hasLightOuterBorder(bmp)) {
            stripLightBackground(bmp);
        }
        return bmp;
    }

    private static boolean hasLightOuterBorder(Bitmap bmp) {
        int lightCount = 0;
        int total = 0;
        int[] coords = {12, 24, SIZE - 25, SIZE - 13};
        for (int x : coords) {
            for (int y : coords) {
                int px = bmp.getPixel(x, y);
                if (Color.alpha(px) > 180) {
                    total++;
                    float lum = (0.299f * Color.red(px) + 0.587f * Color.green(px) + 0.114f * Color.blue(px)) / 255f;
                    if (lum > 0.78f) lightCount++;
                }
            }
        }
        return total >= 4 && lightCount >= (total * 3) / 4;
    }

    private static void stripLightBackground(Bitmap bmp) {
        int[] pixels = new int[SIZE * SIZE];
        bmp.getPixels(pixels, 0, SIZE, 0, 0, SIZE, SIZE);
        for (int i = 0; i < pixels.length; i++) {
            int px = pixels[i];
            if (Color.alpha(px) < 16) continue;
            int r = Color.red(px);
            int g = Color.green(px);
            int b = Color.blue(px);
            int max = Math.max(r, Math.max(g, b));
            int min = Math.min(r, Math.min(g, b));
            if (min > 218 && (max - min) < 26) {
                pixels[i] = Color.TRANSPARENT;
            }
        }
        bmp.setPixels(pixels, 0, SIZE, 0, 0, SIZE, SIZE);
    }

    private static boolean isForegroundTooDark(Bitmap bmp) {
        double lumSum = 0.0;
        int opaqueCount = 0;
        for (int y = 48; y < SIZE - 48; y += 8) {
            for (int x = 48; x < SIZE - 48; x += 8) {
                int px = bmp.getPixel(x, y);
                if (Color.alpha(px) > 100) {
                    double lum = (0.299 * Color.red(px) + 0.587 * Color.green(px) + 0.114 * Color.blue(px)) / 255.0;
                    lumSum += lum;
                    opaqueCount++;
                }
            }
        }
        return opaqueCount > 0 && (lumSum / opaqueCount) < 0.34;
    }

    private static void logStatsThrottled(String host, String style) {
        int total = CUSTOM_HITS.get() + AUTO_HITS.get();
        long now = System.currentTimeMillis();
        if (total > 3 && (now - lastLogMs < 8000L)) return;
        lastLogMs = now;
        XposedBridge.log("[OneUI9DarkIcons] ACTIVE host=" + host + " style=" + style
                + " custom=" + CUSTOM_HITS.get() + " auto=" + AUTO_HITS.get());
    }
}
