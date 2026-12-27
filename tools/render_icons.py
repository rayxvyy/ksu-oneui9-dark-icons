#!/usr/bin/env python3
"""
Render/copy all high-res 256x256 PNG icons (Figma iOS 27 Light & Dark,
One UI 9 Dark, and official Liquid Glass templates) into
engine_src/assets/icons/ so they are bundled directly inside
OneUI9DarkIconsEngine.apk (100% SELinux-safe).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "apps.json"
PREVIEWS_DIR = ROOT / "module" / "webroot" / "previews"
CUSTOM_DIR = ROOT / "custom_icons"
OUT_ICONS_DIR = ROOT / "engine_src" / "assets" / "icons"


def main() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    styles = cfg["styles"]
    apps = cfg["apps"]

    rsvg = shutil.which("rsvg-convert")
    if not rsvg:
        print("ERROR: `rsvg-convert` not found (install librsvg2-bin on Linux).", file=sys.stderr)
        sys.exit(2)

    if OUT_ICONS_DIR.exists():
        shutil.rmtree(OUT_ICONS_DIR)

    count = 0

    # 1. Copy all pre-prepared custom PNGs (including all 43 Figma iOS 27 Light,
    #    43 Figma iOS 27 Dark, and both Liquid Glass templates!)
    for sub in ("ios27_light", "ios27_dark", "oneui_dark", "templates"):
        src_sub = CUSTOM_DIR / sub
        if not src_sub.is_dir():
            continue
        dst_sub = OUT_ICONS_DIR / sub
        dst_sub.mkdir(parents=True, exist_ok=True)
        for png in src_sub.glob("*.png"):
            shutil.copy2(png, dst_sub / png.name)
            count += 1

    # 2. Render SVG fallbacks for any catalog app not already covered by a custom/Figma PNG
    for style_id in styles:
        style_out = OUT_ICONS_DIR / style_id
        style_out.mkdir(parents=True, exist_ok=True)
        for app in apps:
            app_id = app["id"]
            pkg = app["package"]
            dst = style_out / f"{pkg}.png"
            if dst.exists():
                continue

            custom_by_id = CUSTOM_DIR / style_id / f"{app_id}.png"
            if custom_by_id.exists():
                shutil.copy2(custom_by_id, dst)
            else:
                svg = PREVIEWS_DIR / style_id / f"{app_id}.svg"
                if not svg.exists():
                    continue
                subprocess.run(
                    [rsvg, "-w", "256", "-h", "256", "-o", str(dst), str(svg)],
                    check=True,
                )
            count += 1

    print(f"Prepared {count} high-res 256x256 PNG assets in {OUT_ICONS_DIR}")


if __name__ == "__main__":
    main()
