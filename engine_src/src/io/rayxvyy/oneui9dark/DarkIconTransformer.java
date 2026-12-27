package io.rayxvyy.oneui9dark;

import android.app.Application;
import android.content.ContentResolver;
import android.content.res.Configuration;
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
import android.graphics.PorterDuff;
import android.graphics.PorterDuffColorFilter;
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
    private static volatile String cachedStyle = "ios27_auto";
    private static volatile boolean cachedUniversal = true;
    private static volatile long lastConfigReadMs = 0L;
    private static volatile long lastLogMs = 0L;

    private static volatile Bitmap darkTemplateBmp = null;
    private static volatile Bitmap lightTemplateBmp = null;
    private static volatile boolean templatesLoaded = false;

    private static final LruCache<String, Bitmap> ICON_CACHE = new LruCache<String, Bitmap>(220);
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

    private static boolean isSystemDarkMode() {
        try {
            int mode = Resources.getSystem().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK;
            return mode == Configuration.UI_MODE_NIGHT_YES;
        } catch (Throwable ignored) {
            return true;
        }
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

    private static void ensureTemplatesLoaded() {
        if (templatesLoaded) return;
        templatesLoaded = true;
        darkTemplateBmp = loadAssetBitmap("assets/icons/templates/ios27_dark_template.png");
        lightTemplateBmp = loadAssetBitmap("assets/icons/templates/ios27_light_template.png");
    }

    public static Drawable transform(String packageName, Drawable original, String hostProcess) {
        if (packageName == null || packageName.isEmpty() || original == null) {
            return original;
        }
        refreshConfigIfNeeded();
        String configured = cachedStyle;
        if ("stock".equals(configured)) {
            return original;
        }

        // Resolve effective style for ios27_auto based on live System Light/Dark mode
        String effectiveStyle = configured;
        if ("ios27_auto".equals(configured)) {
            effectiveStyle = isSystemDarkMode() ? "ios27_dark" : "ios27_light";
        }

        String cacheKey = effectiveStyle + ":" + packageName;
        Bitmap cached = ICON_CACHE.get(cacheKey);
        if (cached != null && !cached.isRecycled()) {
            logStatsThrottled(hostProcess, effectiveStyle);
            return new BitmapDrawable(Resources.getSystem(), cached);
        }

        // 1. Check bundled official Figma iOS 27 (Light or Dark) / One UI 9 PNG first
        Bitmap customBmp = loadAssetBitmap("assets/icons/" + effectiveStyle + "/" + packageName + ".png");
        if (customBmp != null) {
            ICON_CACHE.put(cacheKey, customBmp);
            CUSTOM_HITS.incrementAndGet();
            logStatsThrottled(hostProcess, effectiveStyle);
            return new BitmapDrawable(Resources.getSystem(), customBmp);
        }

        // 2. Real-Time iOS 27 4-Case Auto-Adapt Engine for ANY 3rd-party app
        if (!cachedUniversal) {
            return original;
        }

        try {
            ensureTemplatesLoaded();
            Bitmap adapted;
            if ("ios27_light".equals(effectiveStyle)) {
                adapted = autoAdaptLight(original);
            } else {
                adapted = autoAdaptDark(original, "ios27_dark".equals(effectiveStyle));
            }
            if (adapted != null) {
                ICON_CACHE.put(cacheKey, adapted);
                AUTO_HITS.incrementAndGet();
                logStatsThrottled(hostProcess, effectiveStyle);
                return new BitmapDrawable(Resources.getSystem(), adapted);
            }
        } catch (Throwable ignored) {}

        return original;
    }

    private static Bitmap loadAssetBitmap(String entryName) {
        String apk = moduleApkPath;
        if (apk == null || apk.isEmpty()) return null;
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

    /**
     * iOS 27 Light Mode auto-adaptation: applies authentic iOS squircle mask + subtle
     * Liquid Glass specular highlight & rim while preserving the app's native light colors.
     */
    private static Bitmap autoAdaptLight(Drawable original) {
        Bitmap out = Bitmap.createBitmap(SIZE, SIZE, Bitmap.Config.ARGB_8888);
        Canvas canvas = new Canvas(out);

        float inset = 2f;
        float radius = SIZE * 0.225f;
        RectF rect = new RectF(inset, inset, SIZE - inset, SIZE - inset);
        Path clip = new Path();
        clip.addRoundRect(rect, radius, radius, Path.Direction.CW);

        int save = canvas.save();
        canvas.clipPath(clip);

        if (lightTemplateBmp != null && !lightTemplateBmp.isRecycled()) {
            canvas.drawBitmap(lightTemplateBmp, null, rect, new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG));
        }

        Drawable copy = original.getConstantState() != null ? original.getConstantState().newDrawable().mutate() : original;
        copy.setBounds(0, 0, SIZE, SIZE);
        copy.draw(canvas);

        // Subtle Liquid Glass top specular reflection
        Paint sheen = new Paint(Paint.ANTI_ALIAS_FLAG);
        sheen.setShader(new LinearGradient(
                0, inset, 0, SIZE * 0.45f,
                Color.argb(32, 255, 255, 255),
                Color.argb(0, 255, 255, 255),
                Shader.TileMode.CLAMP
        ));
        canvas.drawRect(rect.left, rect.top, rect.right, SIZE * 0.45f, sheen);
        canvas.restoreToCount(save);

        Paint rim = new Paint(Paint.ANTI_ALIAS_FLAG);
        rim.setStyle(Paint.Style.STROKE);
        rim.setStrokeWidth(2.5f);
        rim.setColor(Color.argb(72, 255, 255, 255));
        canvas.drawRoundRect(rect, radius, radius, rim);
        return out;
    }

    /**
     * iOS 27 Dark Mode 4-Case Auto-Adapt Engine:
     *  Case 1: Vibrant solid bg + white glyph -> dark Liquid Glass plate + glyph tinted with extracted bg accent
     *  Case 2: Light/white bg + colored glyph -> dark Liquid Glass plate + vivid colored glyph
     *  Case 3: Light/white bg + dark/black glyph -> dark Liquid Glass plate + inverted luminous white glyph
     *  Case 4: Complex/photographic icon -> safe dark dimming + Liquid Glass rim (never breaks artwork)
     */
    private static Bitmap autoAdaptDark(Drawable original, boolean isIos) {
        Bitmap out = Bitmap.createBitmap(SIZE, SIZE, Bitmap.Config.ARGB_8888);
        Canvas canvas = new Canvas(out);

        float inset = isIos ? 2f : 6f;
        float radius = isIos ? (SIZE * 0.225f) : 74f;
        RectF rect = new RectF(inset, inset, SIZE - inset, SIZE - inset);
        Path clipPath = new Path();
        clipPath.addRoundRect(rect, radius, radius, Path.Direction.CW);

        int save = canvas.save();
        canvas.clipPath(clipPath);

        // Draw dark baseplate (official Figma iOS 27 Dark Liquid Glass template or One UI obsidian)
        if (isIos && darkTemplateBmp != null && !darkTemplateBmp.isRecycled()) {
            canvas.drawBitmap(darkTemplateBmp, null, rect, new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG));
        } else {
            Paint bgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
            int topColor = isIos ? Color.parseColor("#25252B") : Color.parseColor("#1E232E");
            int botColor = isIos ? Color.parseColor("#0B0B0F") : Color.parseColor("#111319");
            bgPaint.setShader(new LinearGradient(0, inset, 0, SIZE - inset, topColor, botColor, Shader.TileMode.CLAMP));
            canvas.drawRect(rect, bgPaint);
        }

        if (original instanceof AdaptiveIconDrawable) {
            AdaptiveIconDrawable adaptive = (AdaptiveIconDrawable) original;
            Bitmap fgBmp = renderLayer(adaptive.getForeground());
            Bitmap bgBmp = renderLayer(adaptive.getBackground());

            if (fgBmp != null) {
                ColorStats fgStats = analyzeBitmap(fgBmp, 40, SIZE - 40);
                int bgAccent = (bgBmp != null) ? extractVibrantAccent(bgBmp) : 0;

                Paint fgPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
                if (bgAccent != 0 && fgStats.avgSat < 0.22f && fgStats.avgLum > 0.72f) {
                    // Case 1: White glyph on vibrant background -> tint glyph with extracted vibrant accent!
                    int boosted = boostAccentForDark(bgAccent);
                    fgPaint.setColorFilter(new PorterDuffColorFilter(boosted, PorterDuff.Mode.SRC_IN));
                } else if (fgStats.avgLum < 0.34f && fgStats.avgSat < 0.25f) {
                    // Case 3: Dark/black glyph -> invert to crisp luminous silver/white
                    ColorMatrix invert = new ColorMatrix(new float[]{
                            -0.92f, 0f, 0f, 0f, 248f,
                            0f, -0.92f, 0f, 0f, 248f,
                            0f, 0f, -0.92f, 0f, 248f,
                            0f, 0f, 0f, 1f, 0f
                    });
                    fgPaint.setColorFilter(new ColorMatrixColorFilter(invert));
                } else {
                    // Case 2: Colored glyph -> subtle vibrancy boost
                    ColorMatrix sat = new ColorMatrix();
                    sat.setSaturation(1.16f);
                    fgPaint.setColorFilter(new ColorMatrixColorFilter(sat));
                }

                canvas.drawBitmap(fgBmp, null, rect, fgPaint);
                fgBmp.recycle();
            }
            if (bgBmp != null) bgBmp.recycle();
        } else {
            // Legacy non-adaptive icon: check if it has a clean light border or is a complex/photo icon (Case 4)
            Bitmap fullBmp = renderLayer(original);
            if (fullBmp != null) {
                if (hasLightOuterBorder(fullBmp)) {
                    stripLightBackground(fullBmp);
                    ColorStats fgStats = analyzeBitmap(fullBmp, 44, SIZE - 44);
                    Paint fgPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
                    if (fgStats.avgLum < 0.34f && fgStats.avgSat < 0.25f) {
                        ColorMatrix invert = new ColorMatrix(new float[]{
                                -0.92f, 0f, 0f, 0f, 248f,
                                0f, -0.92f, 0f, 0f, 248f,
                                0f, 0f, -0.92f, 0f, 248f,
                                0f, 0f, 0f, 1f, 0f
                        });
                        fgPaint.setColorFilter(new ColorMatrixColorFilter(invert));
                    } else {
                        ColorMatrix sat = new ColorMatrix();
                        sat.setSaturation(1.15f);
                        fgPaint.setColorFilter(new ColorMatrixColorFilter(sat));
                    }
                    float pad = SIZE * 0.14f;
                    canvas.drawBitmap(fullBmp, null, new RectF(pad, pad, SIZE - pad, SIZE - pad), fgPaint);
                } else {
                    // Case 4: Complex / photographic / game icon -> graceful dark dimming + glass rim
                    Paint dimPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
                    ColorMatrix dim = new ColorMatrix(new float[]{
                            0.82f, 0f, 0f, 0f, 0f,
                            0f, 0.82f, 0f, 0f, 0f,
                            0f, 0f, 0.82f, 0f, 0f,
                            0f, 0f, 0f, 1f, 0f
                    });
                    dimPaint.setColorFilter(new ColorMatrixColorFilter(dim));
                    canvas.drawBitmap(fullBmp, null, rect, dimPaint);
                }
                fullBmp.recycle();
            }
        }

        canvas.restoreToCount(save);

        Paint rimPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        rimPaint.setStyle(Paint.Style.STROKE);
        rimPaint.setStrokeWidth(2.5f);
        rimPaint.setColor(isIos ? Color.argb(48, 255, 255, 255) : Color.argb(34, 180, 200, 240));
        canvas.drawRoundRect(rect, radius, radius, rimPaint);

        return out;
    }

    private static Bitmap renderLayer(Drawable drawable) {
        if (drawable == null) return null;
        Bitmap bmp = Bitmap.createBitmap(SIZE, SIZE, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(bmp);
        Drawable copy = drawable.getConstantState() != null ? drawable.getConstantState().newDrawable().mutate() : drawable;
        copy.setBounds(0, 0, SIZE, SIZE);
        copy.draw(c);
        return bmp;
    }

    private static final class ColorStats {
        float avgLum;
        float avgSat;
    }

    private static ColorStats analyzeBitmap(Bitmap bmp, int start, int end) {
        ColorStats stats = new ColorStats();
        float[] hsv = new float[3];
        double lumSum = 0.0;
        double satSum = 0.0;
        int count = 0;
        for (int y = start; y < end; y += 8) {
            for (int x = start; x < end; x += 8) {
                int px = bmp.getPixel(x, y);
                if (Color.alpha(px) > 110) {
                    int r = Color.red(px), g = Color.green(px), b = Color.blue(px);
                    lumSum += (0.299 * r + 0.587 * g + 0.114 * b) / 255.0;
                    Color.RGBToHSV(r, g, b, hsv);
                    satSum += hsv[1];
                    count++;
                }
            }
        }
        if (count > 0) {
            stats.avgLum = (float) (lumSum / count);
            stats.avgSat = (float) (satSum / count);
        }
        return stats;
    }

    private static int extractVibrantAccent(Bitmap bgBmp) {
        float[] hsv = new float[3];
        long rSum = 0, gSum = 0, bSum = 0;
        int vibrantCount = 0;
        int totalCount = 0;
        for (int y = 32; y < SIZE - 32; y += 12) {
            for (int x = 32; x < SIZE - 32; x += 12) {
                int px = bgBmp.getPixel(x, y);
                if (Color.alpha(px) < 150) continue;
                totalCount++;
                int r = Color.red(px), g = Color.green(px), b = Color.blue(px);
                Color.RGBToHSV(r, g, b, hsv);
                if (hsv[1] > 0.35f && hsv[2] > 0.25f) {
                    rSum += r;
                    gSum += g;
                    bSum += b;
                    vibrantCount++;
                }
            }
        }
        if (totalCount == 0 || vibrantCount < (totalCount / 3)) {
            return 0;
        }
        return Color.rgb((int) (rSum / vibrantCount), (int) (gSum / vibrantCount), (int) (bSum / vibrantCount));
    }

    private static int boostAccentForDark(int color) {
        float[] hsv = new float[3];
        Color.colorToHSV(color, hsv);
        hsv[1] = Math.min(1.0f, Math.max(hsv[1], 0.65f));
        hsv[2] = Math.min(1.0f, Math.max(hsv[2], 0.88f));
        return Color.HSVToColor(hsv);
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
            int r = Color.red(px), g = Color.green(px), b = Color.blue(px);
            int max = Math.max(r, Math.max(g, b));
            int min = Math.min(r, Math.min(g, b));
            if (min > 218 && (max - min) < 26) {
                pixels[i] = Color.TRANSPARENT;
            }
        }
        bmp.setPixels(pixels, 0, SIZE, 0, 0, SIZE, SIZE);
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
