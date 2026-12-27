#!/usr/bin/env python3
"""
Slice all 47 Light (Default) and 47 Dark iOS 27 icons + both Light & Dark
Liquid Glass blank templates from the 4x Figma exports.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
META_XML = Path(r"C:\Users\Nafay\.gemini\antigravity\brain\4ef7b019-f797-47bd-95de-0c1860a8cd73\.system_generated\steps\324\output.txt")
SYS_IMG = ROOT / "figma_raw" / "system_icons_4x.png"
TPL_IMG = ROOT / "figma_raw" / "custom_templates_4x.png"

OUT_LIGHT = ROOT / "figma_icons" / "ios27_light"
OUT_DARK = ROOT / "figma_icons" / "ios27_dark"
OUT_TPL = ROOT / "figma_icons" / "templates"


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def main() -> None:
    OUT_LIGHT.mkdir(parents=True, exist_ok=True)
    OUT_DARK.mkdir(parents=True, exist_ok=True)
    OUT_TPL.mkdir(parents=True, exist_ok=True)

    sys_im = Image.open(SYS_IMG).convert("RGBA")
    tpl_im = Image.open(TPL_IMG).convert("RGBA")
    scale_x = sys_im.width / 3868.0
    scale_y = sys_im.height / 190.0
    print(f"System sheet: {sys_im.size} (scale {scale_x:.2f}x{scale_y:.2f})")
    print(f"Template sheet: {tpl_im.size}")

    xml_text = META_XML.read_text(encoding="utf-8")
    # Extract symbols inside _System Icons
    pattern = re.compile(
        r'<symbol id="[^"]+" name="Icon=([^",]+), Mode=(Default|Dark)" x="(\d+)" y="(\d+)" width="(\d+)" height="(\d+)"'
    )
    light_count = 0
    dark_count = 0
    names = []

    for m in pattern.finditer(xml_text):
        icon_name, mode, x, y, w, h = m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6))
        box = (
            round(x * scale_x),
            round(y * scale_y),
            round((x + w) * scale_x),
            round((y + h) * scale_y),
        )
        crop = sys_im.crop(box).resize((256, 256), Image.Resampling.LANCZOS)
        slug = slugify(icon_name)
        if mode == "Default":
            crop.save(OUT_LIGHT / f"{slug}.png")
            light_count += 1
            names.append((icon_name, slug))
        else:
            crop.save(OUT_DARK / f"{slug}.png")
            dark_count += 1

    # Slice Light & Dark blank Liquid Glass templates from _Custom Icon (100x190 at 4x)
    tx = tpl_im.width / 100.0
    ty = tpl_im.height / 190.0
    light_tpl = tpl_im.crop((round(20 * tx), round(20 * ty), round(86 * tx), round(86 * ty))).resize((256, 256), Image.Resampling.LANCZOS)
    dark_tpl = tpl_im.crop((round(20 * tx), round(100 * ty), round(86 * tx), round(166 * ty))).resize((256, 256), Image.Resampling.LANCZOS)
    light_tpl.save(OUT_TPL / "ios27_light_template.png")
    dark_tpl.save(OUT_TPL / "ios27_dark_template.png")

    print(f"Sliced {light_count} Light icons, {dark_count} Dark icons, and 2 Liquid Glass templates!")

    # Build a crisp contact sheet preview showing a sample of Light vs Dark + Templates
    sample_slugs = [
        "phone", "messages", "camera", "photos", "settings", "safari",
        "calendar", "clock", "calculator", "files", "notes", "weather",
        "app_store", "music", "health", "maps", "mail", "contacts",
    ]
    cols = 9
    cell = 96
    pad = 16
    w = cols * (cell + pad) + pad
    h = 4 * (cell + pad) + 110
    sheet = Image.new("RGBA", (w, h), (18, 20, 26, 255))

    for idx, slug in enumerate(sample_slugs[:9]):
        x = pad + idx * (cell + pad)
        p_l = OUT_LIGHT / f"{slug}.png"
        p_d = OUT_DARK / f"{slug}.png"
        if p_l.exists():
            sheet.paste(Image.open(p_l).resize((cell, cell), Image.Resampling.LANCZOS), (x, 24), Image.open(p_l).resize((cell, cell), Image.Resampling.LANCZOS))
        if p_d.exists():
            sheet.paste(Image.open(p_d).resize((cell, cell), Image.Resampling.LANCZOS), (x, 24 + cell + pad), Image.open(p_d).resize((cell, cell), Image.Resampling.LANCZOS))

    for idx, slug in enumerate(sample_slugs[9:18]):
        x = pad + idx * (cell + pad)
        p_l = OUT_LIGHT / f"{slug}.png"
        p_d = OUT_DARK / f"{slug}.png"
        if p_l.exists():
            sheet.paste(Image.open(p_l).resize((cell, cell), Image.Resampling.LANCZOS), (x, 60 + 2 * (cell + pad)), Image.open(p_l).resize((cell, cell), Image.Resampling.LANCZOS))
        if p_d.exists():
            sheet.paste(Image.open(p_d).resize((cell, cell), Image.Resampling.LANCZOS), (x, 60 + 3 * (cell + pad)), Image.open(p_d).resize((cell, cell), Image.Resampling.LANCZOS))

    preview_out = ROOT / "figma_icons" / "preview_light_vs_dark.png"
    sheet.save(preview_out)
    print(f"Saved preview sheet: {preview_out}")


if __name__ == "__main__":
    main()
