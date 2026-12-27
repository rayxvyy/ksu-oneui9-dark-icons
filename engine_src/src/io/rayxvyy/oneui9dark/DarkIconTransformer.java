package io.rayxvyy.oneui9dark;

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
import android.util.LruCache;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileOutputStream;
import java.io.FileReader;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.atomic.AtomicInteger;

public final class DarkIconTransformer {
    private static final String SHARED_DIR = "/data/local/tmp/oneui9_dark_icons";
    private static final String STATE_FILE = SHARED_DIR + "/state.conf";
    private static final String ICONS_DIR = SHARED_DIR + "/icons";
    private static final String STATUS_FILE = SHARED_DIR + "/runtime/hook_status.json";

    private static final int SIZE = 256;

    private static volatile String cachedStyle = "ios27_dark";
    private static volatile boolean cachedUniversal = true;
    private static volatile long lastConfigReadMs = 0L;

    private static final LruCache<String, Bitmap> ICON_CACHE = new LruCache<String, Bitmap>(160);
    private static final AtomicInteger CUSTOM_HITS = new AtomicInteger(0);
    private static final AtomicInteger AUTO_HITS = new AtomicInteger(0);
    private static volatile long lastStatusWriteMs = 0L;

    private DarkIconTransformer() {}

    public static void refreshConfigIfNeeded() {
        long now = System.currentTimeMillis();
        if (now - lastConfigReadMs < 2500L) {
            return;
        }
        lastConfigReadMs = now;

        File f = new File(STATE_FILE);
        if (!f.exists() || !f.canRead()) {
            return;
        }
        String newStyle = cachedStyle;
        boolean newUniversal = cachedUniversal;
        try (BufferedReader br = new BufferedReader(new FileReader(f))) {
            String line;
            while ((line = br.readLine()) != null) {
                line = line.trim();
                if (line.startsWith("STYLE=")) {
                    newStyle = line.substring(6).trim();
                } else if (line.startsWith("UNIVERSAL_DARK_ALL=")) {
                    newUniversal = "1".equals(line.substring(19).trim());
                }
            }
        } catch (Throwable ignored) {}

        if (!newStyle.equals(cachedStyle) || newUniversal != cachedUniversal) {
            cachedStyle = newStyle;
            cachedUniversal = newUniversal;
            ICON_CACHE.evictAll();
        }
    }

    public static Drawable transform(String packageName, Drawable original, String hostProcess) {
        if (packageName == null || packageName.isEmpty() || original == null) {
            return original;
        }
        refreshConfigIfNeeded();
        String style = cachedStyle;
        if ("stock".equals(style)) {
            writeHeartbeat(hostProcess, style);
            return original;
        }

        String cacheKey = style + ":" + packageName;
        Bitmap cached = ICON_CACHE.get(cacheKey);
        if (cached != null && !cached.isRecycled()) {
            writeHeartbeat(hostProcess, style);
            return new BitmapDrawable(Resources.getSystem(), cached);
        }

        // 1. Check custom bundled PNG first
        File customFile = new File(ICONS_DIR + "/" + style + "/" + packageName + ".png");
        if (customFile.exists() && customFile.canRead()) {
            Bitmap customBmp = BitmapFactory.decodeFile(customFile.getAbsolutePath());
            if (customBmp != null) {
                ICON_CACHE.put(cacheKey, customBmp);
                CUSTOM_HITS.incrementAndGet();
                writeHeartbeat(hostProcess, style);
                return new BitmapDrawable(Resources.getSystem(), customBmp);
            }
        }

        // 2. Universal iOS-Style Auto-Dark for ALL other 3rd-party apps
        if (!cachedUniversal) {
            return original;
        }

        try {
            Bitmap autoBmp = autoDarken(original, "ios27_dark".equals(style));
            if (autoBmp != null) {
                ICON_CACHE.put(cacheKey, autoBmp);
                AUTO_HITS.incrementAndGet();
                writeHeartbeat(hostProcess, style);
                return new BitmapDrawable(Resources.getSystem(), autoBmp);
            }
        } catch (Throwable ignored) {}

        return original;
    }

    private static Bitmap autoDarken(Drawable original, boolean isIos) {
        Bitmap out = Bitmap.createBitmap(SIZE, SIZE, Bitmap.Config.ARGB_8888);
        Canvas canvas = new Canvas(out);

        // Clip to squircle / iOS rounded square
        float inset = 8f;
        float radius = isIos ? 58f : 74f;
        RectF rect = new RectF(inset, inset, SIZE - inset, SIZE - inset);
        Path clipPath = new Path();
        clipPath.addRoundRect(rect, radius, radius, Path.Direction.CW);

        int save = canvas.save();
        canvas.clipPath(clipPath);

        // Dark background gradient
        Paint bgPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        int topColor = isIos ? Color.parseColor("#25252B") : Color.parseColor("#1E232E");
        int botColor = isIos ? Color.parseColor("#0B0B0F") : Color.parseColor("#111319");
        bgPaint.setShader(new LinearGradient(0, inset, 0, SIZE - inset, topColor, botColor, Shader.TileMode.CLAMP));
        canvas.drawRect(rect, bgPaint);

        // iOS 27 Liquid Glass top sheen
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

        // Extract foreground glyph
        Bitmap fgBmp = extractForeground(original);
        if (fgBmp != null) {
            boolean tooDark = isForegroundTooDark(fgBmp);
            Paint fgPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
            if (tooDark) {
                // Invert dark/black logos into crisp luminous white/silver on dark surface
                ColorMatrix invert = new ColorMatrix(new float[]{
                        -0.92f, 0f, 0f, 0f, 248f,
                        0f, -0.92f, 0f, 0f, 248f,
                        0f, 0f, -0.92f, 0f, 248f,
                        0f, 0f, 0f, 1f, 0f
                });
                fgPaint.setColorFilter(new ColorMatrixColorFilter(invert));
            } else {
                // Subtle vibrancy boost so colors pop on obsidian like iOS Dark Mode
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

        // Subtle glass/obsidian specular border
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

        // Legacy non-adaptive icon: draw and strip white/bright outer background if present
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
                int a = Color.alpha(px);
                if (a > 180) {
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
            int a = Color.alpha(px);
            if (a < 16) continue;
            int r = Color.red(px);
            int g = Color.green(px);
            int b = Color.blue(px);
            int max = Math.max(r, Math.max(g, b));
            int min = Math.min(r, Math.min(g, b));
            int diff = max - min;
            if (min > 218 && diff < 26) {
                pixels[i] = Color.TRANSPARENT;
            }
        }
        bmp.setPixels(pixels, 0, SIZE, 0, 0, SIZE, SIZE);
    }

    private static boolean isForegroundTooDark(Bitmap bmp) {
        double lumSum = 0.0;
        int opaqueCount = 0;
        // Sample center safe zone (stride 8 for speed)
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
        if (opaqueCount == 0) return false;
        return (lumSum / opaqueCount) < 0.34;
    }

    private static void writeHeartbeat(String hostProcess, String style) {
        long now = System.currentTimeMillis();
        if (now - lastStatusWriteMs < 4000L) {
            return;
        }
        lastStatusWriteMs = now;
        try {
            File out = new File(STATUS_FILE);
            String json = "{\"hookActive\":true,\"host\":\"" + hostProcess
                    + "\",\"style\":\"" + style
                    + "\",\"customCount\":" + CUSTOM_HITS.get()
                    + ",\"autoCount\":" + AUTO_HITS.get()
                    + ",\"ts\":" + now + "}\n";
            try (FileOutputStream fos = new FileOutputStream(out, false)) {
                fos.write(json.getBytes(StandardCharsets.UTF_8));
            }
        } catch (Throwable ignored) {}
    }
}
