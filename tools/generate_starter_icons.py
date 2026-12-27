#!/usr/bin/env python3
"""
Generate Android 17 / One UI 9 RRO overlay sources and WebUI preview SVGs
for both 'oneui_dark' and 'ios27_dark' icon styles.

If a custom PNG exists in custom_icons/<style>/<app_id>.png, it is used in place
of the generated vector foreground/launcher icon.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "apps.json"
OVERLAYS_SRC = ROOT / "overlays_src"
CUSTOM_ICONS = ROOT / "custom_icons"
WEBROOT_PREVIEWS = ROOT / "module" / "webroot" / "previews"

# Clean 108x108 adaptive-icon safe-zone vector paths (centered around 54,54, safe radius 33)
GLYPH_PATHS: dict[str, list[tuple[str, float]]] = {
    "phone": [
        ("M37.5,33.5 C39.5,31.5 42.5,31.5 44.5,33.8 L48.2,38.4 C49.8,40.4 49.6,43.2 47.8,45.0 L45.3,47.5 C47.9,52.8 52.2,57.1 57.5,59.7 L60.0,57.2 C61.8,55.4 64.6,55.2 66.6,56.8 L71.2,60.5 C73.5,62.5 73.5,65.5 71.5,67.5 L68.2,70.8 C65.4,73.6 60.8,74.2 56.8,72.4 C46.4,67.7 37.3,58.6 32.6,48.2 C30.8,44.2 31.4,39.6 34.2,36.8 Z", 1.0),
    ],
    "messages": [
        ("M32,40 C32,34.5 36.5,30 42,30 L66,30 C71.5,30 76,34.5 76,40 L76,56 C76,61.5 71.5,66 66,66 L52,66 L41,74 L41,66 C36,65.4 32,61.1 32,56 Z", 1.0),
        ("M43,45 L65,45 L65,48.5 L43,48.5 Z", 0.35),
        ("M43,52.5 L58,52.5 L58,56 L43,56 Z", 0.35),
    ],
    "contacts": [
        ("M54,32 C59.8,32 64.5,36.7 64.5,42.5 C64.5,48.3 59.8,53 54,53 C48.2,53 43.5,48.3 43.5,42.5 C43.5,36.7 48.2,32 54,32 Z", 1.0),
        ("M34,71 C34,61.8 42.9,56.5 54,56.5 C65.1,56.5 74,61.8 74,71 L74,73.5 C74,74.8 72.9,76 71.5,76 L36.5,76 C35.1,76 34,74.8 34,73.5 Z", 0.9),
    ],
    "camera": [
        ("M33,42 C33,38.7 35.7,36 39,36 L44,36 L47,32 L61,32 L64,36 L69,36 C72.3,36 75,38.7 75,42 L75,67 C75,70.3 72.3,73 69,73 L39,73 C35.7,73 33,70.3 33,67 Z", 0.95),
        ("M54,44 C59.8,44 64.5,48.7 64.5,54.5 C64.5,60.3 59.8,65 54,65 C48.2,65 43.5,60.3 43.5,54.5 C43.5,48.7 48.2,44 54,44 Z", 0.25),
        ("M54,48.5 C57.3,48.5 60,51.2 60,54.5 C60,57.8 57.3,60.5 54,60.5 C50.7,60.5 48,57.8 48,54.5 C48,51.2 50.7,48.5 54,48.5 Z", 1.0),
    ],
    "gallery": [
        ("M54,31 C58.5,31 61.5,36.5 58.8,42.5 C57.2,46.0 54,48.5 54,48.5 C54,48.5 50.8,46.0 49.2,42.5 C46.5,36.5 49.5,31 54,31 Z", 1.0),
        ("M54,77 C49.5,77 46.5,71.5 49.2,65.5 C50.8,62.0 54,59.5 54,59.5 C54,59.5 57.2,62.0 58.8,65.5 C61.5,71.5 58.5,77 54,77 Z", 0.85),
        ("M31,54 C31,49.5 36.5,46.5 42.5,49.2 C46.0,50.8 48.5,54 48.5,54 C48.5,54 46.0,57.2 42.5,58.8 C36.5,61.5 31,58.5 31,54 Z", 0.85),
        ("M77,54 C77,58.5 71.5,61.5 65.5,58.8 C62.0,57.2 59.5,54 59.5,54 C59.5,54 62.0,50.8 65.5,49.2 C71.5,46.5 77,49.5 77,54 Z", 1.0),
        ("M54,49.5 C56.5,49.5 58.5,51.5 58.5,54 C58.5,56.5 56.5,58.5 54,58.5 C51.5,58.5 49.5,56.5 49.5,54 C49.5,51.5 51.5,49.5 54,49.5 Z", 1.0),
    ],
    "settings": [
        ("M50.5,31 L57.5,31 L59,36.8 C60.7,37.3 62.3,38.0 63.8,38.9 L69,35.8 L73.9,40.7 L70.8,45.9 C71.7,47.4 72.4,49.0 72.9,50.7 L78.7,52.2 L78.7,59.2 L72.9,60.7 C72.4,62.4 71.7,64.0 70.8,65.5 L73.9,70.7 L69,75.6 L63.8,72.5 C62.3,73.4 60.7,74.1 59,74.6 L57.5,80.4 L50.5,80.4 L49,74.6 C47.3,74.1 45.7,73.4 44.2,72.5 L39,75.6 L34.1,70.7 L37.2,65.5 C36.3,64.0 35.6,62.4 35.1,60.7 L29.3,59.2 L29.3,52.2 L35.1,50.7 C35.6,49.0 36.3,47.4 37.2,45.9 L34.1,40.7 L39,35.8 L44.2,38.9 C45.7,38.0 47.3,37.3 49,36.8 Z", 0.95),
        ("M54,47.2 C58.7,47.2 62.5,51.0 62.5,55.7 C62.5,60.4 58.7,64.2 54,64.2 C49.3,64.2 45.5,60.4 45.5,55.7 C45.5,51.0 49.3,47.2 54,47.2 Z", 0.2),
    ],
    "clock": [
        ("M54,31 C66.7,31 77,41.3 77,54 C77,66.7 66.7,77 54,77 C41.3,77 31,66.7 31,54 C31,41.3 41.3,31 54,31 Z", 0.25),
        ("M52,39 L56,39 L56,55 L66,61 L64,64.5 L52,57 Z", 1.0),
        ("M54,35 C64.5,35 73,43.5 73,54 C73,64.5 64.5,73 54,73 C43.5,73 35,64.5 35,54 C35,43.5 43.5,35 54,35 M54,31 C41.3,31 31,41.3 31,54 C31,66.7 41.3,77 54,77 C66.7,77 77,66.7 77,54 C77,41.3 66.7,31 54,31 Z", 0.95),
    ],
    "calendar": [
        ("M34,37 C34,34.2 36.2,32 39,32 L69,32 C71.8,32 74,34.2 74,37 L74,45 L34,45 Z", 1.0),
        ("M34,47 L74,47 L74,70 C74,72.8 71.8,75 69,75 L39,75 C36.2,75 34,72.8 34,70 Z", 0.3),
        ("M42,54 L49,54 L49,61 L42,61 Z M52,54 L59,54 L59,61 L52,61 Z M62,54 L67,54 L67,61 L62,61 Z", 0.95),
    ],
    "calculator": [
        ("M35,32 L73,32 C75.2,32 77,33.8 77,36 L77,46 L31,46 L31,36 C31,33.8 32.8,32 35,32 Z", 0.35),
        ("M35,51 L47,51 L47,61 L35,61 Z M35,64 L47,64 L47,74 L35,74 Z", 0.75),
        ("M50,51 L60,51 L60,61 L50,61 Z M50,64 L60,64 L60,74 L50,74 Z", 0.75),
        ("M63,51 L73,51 L73,74 L63,74 Z", 1.0),
    ],
    "myfiles": [
        ("M32,40 C32,36.7 34.7,34 38,34 L49,34 L54,39 L70,39 C73.3,39 76,41.7 76,45 L76,68 C76,71.3 73.3,74 70,74 L38,74 C34.7,74 32,71.3 32,68 Z", 0.95),
        ("M38,47 L70,47 L70,51 L38,51 Z", 0.25),
    ],
    "internet": [
        ("M54,35 C64.5,35 73,43.5 73,54 C73,64.5 64.5,73 54,73 C43.5,73 35,64.5 35,54 C35,43.5 43.5,35 54,35 Z", 0.85),
        ("M28,60 C35,50 67,38 80,46 C81.5,47 80.5,49.5 78.5,50.5 C64,45 40,54 31,64 C29,65 27,62 28,60 Z", 1.0),
    ],
    "notes": [
        ("M36,31 L65,31 L73,39 L73,73 C73,75.2 71.2,77 69,77 L36,77 C33.8,77 32,75.2 32,73 L32,35 C32,32.8 33.8,31 36,31 Z", 0.9),
        ("M40,47 L65,47 L65,50.5 L40,50.5 Z M40,55 L65,55 L65,58.5 L40,58.5 Z M40,63 L56,63 L56,66.5 L40,66.5 Z", 0.28),
    ],
    "weather": [
        ("M60,34 C66.1,34 71,38.9 71,45 C71,51.1 66.1,56 60,56 C53.9,56 49,51.1 49,45 C49,38.9 53.9,34 60,34 Z", 0.75),
        ("M42,47 C47.5,47 52.1,50.8 53.3,56 L59,56 C63.4,56 67,59.6 67,64 C67,68.4 63.4,72 59,72 L40,72 C34.5,72 30,67.5 30,62 C30,56.9 33.8,52.7 38.7,52.1 C39.7,49.1 40.7,47 42,47 Z", 1.0),
    ],
    "store": [
        ("M35,44 L73,44 L70,73 C69.8,75.2 67.9,77 65.7,77 L42.3,77 C40.1,77 38.2,75.2 38,73 Z", 0.95),
        ("M45,44 L45,39 C45,34.0 49.0,30 54,30 C59.0,30 63,34.0 63,39 L63,44 L59,44 L59,39 C59,36.2 56.8,34 54,34 C51.2,34 49,36.2 49,39 L49,44 Z", 1.0),
    ],
    "music": [
        ("M48,35 L72,31 L72,62 C72,66.4 68.4,70 64,70 C59.6,70 56,66.4 56,62 C56,57.6 59.6,54 64,54 C65.5,54 66.9,54.4 68,55.2 L68,40 L52,42.7 L52,66 C52,70.4 48.4,74 44,74 C39.6,74 36,70.4 36,66 C36,61.6 39.6,58 44,58 C45.5,58 46.9,58.4 48,59.2 Z", 1.0),
    ],
    "health": [
        ("M54,74 C54,74 33,61.5 33,46.5 C33,39.0 38.8,33.5 45.8,33.5 C49.9,33.5 52.6,35.6 54,38.0 C55.4,35.6 58.1,33.5 62.2,33.5 C69.2,33.5 75,39.0 75,46.5 C75,61.5 54,74 54,74 Z", 0.95),
    ],
}


def write_lf(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def make_manifest(overlay_pkg: str, target_pkg: str, label: str, min_sdk: int, target_sdk: int) -> str:
    return f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{overlay_pkg}"
    android:versionCode="100"
    android:versionName="1.0.0">

    <uses-sdk android:minSdkVersion="{min_sdk}" android:targetSdkVersion="{target_sdk}" />

    <overlay
        android:targetPackage="{target_pkg}"
        android:isStatic="false"
        android:priority="100"
        android:resourcesMap="@xml/overlays" />

    <application
        android:hasCode="false"
        android:label="{label}" />
</manifest>
"""


def make_overlays_xml(icon_targets: list[str]) -> str:
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<overlay>"]
    for target in icon_targets:
        if target.endswith("_foreground"):
            val = "@drawable/overlay_ic_foreground"
        elif target.endswith("_background"):
            val = "@drawable/overlay_ic_background"
        else:
            val = "@drawable/overlay_ic_launcher"
        lines.append(f'    <item target="{target}" value="{val}" />')
    lines.append("</overlay>")
    lines.append("")
    return "\n".join(lines)


def make_adaptive_icon_xml(use_custom_png: bool) -> str:
    fg = "@drawable/overlay_custom_icon" if use_custom_png else "@drawable/overlay_ic_foreground"
    return f"""<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/overlay_ic_background" />
    <foreground android:drawable="{fg}" />
    <monochrome android:drawable="@drawable/overlay_ic_monochrome" />
</adaptive-icon>
"""


def make_background_vector(style_cfg: dict) -> str:
    bg_top = style_cfg["bgTop"]
    bg_bottom = style_cfg["bgBottom"]
    rim = style_cfg["rimColor"]
    is_ios = style_cfg["shape"] == "ios_glass"
    gloss = (
        f'    <path android:pathData="M0,0 L108,0 L108,52 C80,62 28,62 0,52 Z" '
        f'android:fillColor="#FFFFFF" android:fillAlpha="0.06" />\n'
        f'    <path android:pathData="M18,18 L90,18 L90,90 L18,90 Z" '
        f'android:strokeColor="{rim}" android:strokeWidth="1.5" android:strokeAlpha="0.45" />'
        if is_ios
        else f'    <path android:pathData="M0,0 L108,0 L108,54 L0,54 Z" '
        f'android:fillColor="{bg_top}" android:fillAlpha="0.45" />'
    )
    return f"""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path android:pathData="M0,0 L108,0 L108,108 L0,108 Z" android:fillColor="{bg_bottom}" />
{gloss}
</vector>
"""


def make_foreground_vector(app_id: str, accent: str, is_ios: bool, monochrome: bool = False) -> str:
    paths = GLYPH_PATHS.get(app_id, GLYPH_PATHS["settings"])
    color = "#FFFFFF" if monochrome else accent
    path_tags: list[str] = []
    if is_ios and not monochrome:
        # Subtle iOS 27 dark ambient glow behind glyph
        path_tags.append(
            f'    <path android:pathData="M54,24 C70.6,24 84,37.4 84,54 C84,70.6 70.6,84 54,84 '
            f'C37.4,84 24,70.6 24,54 C24,37.4 37.4,24 54,24 Z" '
            f'android:fillColor="{color}" android:fillAlpha="0.14" />'
        )
    for d, alpha in paths:
        a = alpha if not monochrome else max(0.4, alpha)
        path_tags.append(
            f'    <path android:pathData="{d}" android:fillColor="{color}" android:fillAlpha="{a:.2f}" />'
        )
    joined = "\n".join(path_tags)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
{joined}
</vector>
"""


def make_preview_svg(app_id: str, style_cfg: dict, accent: str) -> str:
    is_ios = style_cfg["shape"] == "ios_glass"
    bg_top = style_cfg["bgTop"]
    bg_bottom = style_cfg["bgBottom"]
    rim = style_cfg["rimColor"]
    rx = "24" if is_ios else "30"
    paths = GLYPH_PATHS.get(app_id, GLYPH_PATHS["settings"])
    glyph_svg = []
    if is_ios:
        glyph_svg.append(f'  <circle cx="54" cy="54" r="30" fill="{accent}" fill-opacity="0.14"/>')
    for d, alpha in paths:
        glyph_svg.append(f'  <path d="{d}" fill="{accent}" fill-opacity="{alpha:.2f}"/>')
    glass_overlay = (
        '  <path d="M8,32 C8,15 15,8 32,8 L76,8 C93,8 100,15 100,32 L100,48 C72,58 36,58 8,48 Z" '
        'fill="#FFFFFF" fill-opacity="0.06"/>'
        if is_ios
        else ""
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108" width="108" height="108">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{bg_top}"/>
      <stop offset="100%" stop-color="{bg_bottom}"/>
    </linearGradient>
  </defs>
  <rect x="6" y="6" width="96" height="96" rx="{rx}" fill="url(#bg)" stroke="{rim}" stroke-width="1.8"/>
{glass_overlay}
{chr(10).join(glyph_svg)}
</svg>
"""


def main() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    prefix = cfg["overlayPrefix"]
    min_sdk = cfg["minSdk"]
    target_sdk = cfg["targetSdk"]
    styles = cfg["styles"]
    apps = cfg["apps"]

    total = 0
    for style_id, style_cfg in styles.items():
        is_ios = style_cfg["shape"] == "ios_glass"
        for app in apps:
            app_id = app["id"]
            target_pkg = app["package"]
            accent = app["iosAccent"] if is_ios else app["oneuiAccent"]
            overlay_pkg = f"{prefix}.{style_id}.{app_id}"
            label = f"{style_cfg['shortName']} - {app['label']}"

            out_dir = OVERLAYS_SRC / style_id / app_id
            res_dir = out_dir / "res"

            custom_png = CUSTOM_ICONS / style_id / f"{app_id}.png"
            use_custom_png = custom_png.exists()

            write_lf(out_dir / "AndroidManifest.xml", make_manifest(overlay_pkg, target_pkg, label, min_sdk, target_sdk))
            write_lf(res_dir / "xml" / "overlays.xml", make_overlays_xml(app["iconTargets"]))
            write_lf(res_dir / "drawable" / "overlay_ic_launcher.xml", make_adaptive_icon_xml(use_custom_png))
            write_lf(res_dir / "drawable" / "overlay_ic_background.xml", make_background_vector(style_cfg))
            write_lf(res_dir / "drawable" / "overlay_ic_foreground.xml", make_foreground_vector(app_id, accent, is_ios, False))
            write_lf(res_dir / "drawable" / "overlay_ic_monochrome.xml", make_foreground_vector(app_id, accent, is_ios, True))

            if use_custom_png:
                dst = res_dir / "drawable-xxxhdpi" / "overlay_custom_icon.png"
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(custom_png, dst)

            preview_path = WEBROOT_PREVIEWS / style_id / f"{app_id}.svg"
            write_lf(preview_path, make_preview_svg(app_id, style_cfg, accent))
            total += 1

    print(f"Generated {total} RRO overlay projects and WebUI preview SVGs in {OVERLAYS_SRC}")


if __name__ == "__main__":
    main()
