#!/usr/bin/env python3
"""
Render high-res 256x256 PNG icons for the runtime Dark Icon Engine from
module/webroot/previews/<style>/<app_id>.svg (or custom_icons/<style>/<app_id>.png)
into module/icons/<style>/<packageName>.png.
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
    for style_id in styles:
        style_out = OUT_ICONS_DIR / style_id
        style_out.mkdir(parents=True, exist_ok=True)
        for app in apps:
            app_id = app["id"]
            pkg = app["package"]
            dst = style_out / f"{pkg}.png"

            custom_by_id = CUSTOM_DIR / style_id / f"{app_id}.png"
            custom_by_pkg = CUSTOM_DIR / style_id / f"{pkg}.png"
            if custom_by_pkg.exists():
                shutil.copy2(custom_by_pkg, dst)
            elif custom_by_id.exists():
                shutil.copy2(custom_by_id, dst)
            else:
                svg = PREVIEWS_DIR / style_id / f"{app_id}.svg"
                if not svg.exists():
                    raise RuntimeError(f"Missing preview SVG: {svg}")
                subprocess.run(
                    [rsvg, "-w", "256", "-h", "256", "-o", str(dst), str(svg)],
                    check=True,
                )
            count += 1

    print(f"Rendered {count} high-res 256x256 PNG icons into {OUT_ICONS_DIR}")


if __name__ == "__main__":
    main()
