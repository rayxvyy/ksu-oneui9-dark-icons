#!/usr/bin/env python3
"""
Import custom PNG icons from a folder or extract matching Samsung app icons
from an Android Icon Pack APK into custom_icons/<style>/<app_id>.png.

Examples:
  python tools/import_icons.py --style ios27_dark --from-dir ./my_ios_pngs
  python tools/import_icons.py --style oneui_dark --from-apk ./OneDarkIcons.apk
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "apps.json"
CUSTOM_ICONS = ROOT / "custom_icons"


def load_apps() -> list[dict]:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["apps"]


def import_from_dir(src_dir: Path, style: str, apps: list[dict]) -> int:
    out_dir = CUSTOM_ICONS / style
    out_dir.mkdir(parents=True, exist_ok=True)
    imported = 0

    by_id = {a["id"].lower(): a["id"] for a in apps}
    by_pkg = {a["package"].lower(): a["id"] for a in apps}

    for png in src_dir.rglob("*.png"):
        stem = png.stem.lower()
        matched = by_id.get(stem) or by_pkg.get(stem)
        if not matched:
            for pkg, app_id in by_pkg.items():
                if pkg.replace(".", "_") == stem or app_id in stem.split("_"):
                    matched = app_id
                    break
        if matched:
            shutil.copy2(png, out_dir / f"{matched}.png")
            print(f"  [+] {png.name} -> custom_icons/{style}/{matched}.png")
            imported += 1

    return imported


def import_from_apk(apk_path: Path, style: str, apps: list[dict]) -> int:
    out_dir = CUSTOM_ICONS / style
    out_dir.mkdir(parents=True, exist_ok=True)
    imported = 0

    with zipfile.ZipFile(apk_path, "r") as zf:
        names = zf.namelist()
        appfilter_candidates = [n for n in names if n.endswith("appfilter.xml")]
        if not appfilter_candidates:
            print("  [!] No appfilter.xml found inside APK. Trying direct filename match...")
            drawable_map: dict[str, str] = {}
        else:
            raw = zf.read(appfilter_candidates[0]).decode("utf-8", errors="ignore")
            drawable_map = {}
            for m in re.finditer(r'ComponentInfo\{([^/\}]+)[^}]*\}.*?drawable="([^"]+)"', raw):
                drawable_map[m.group(1).lower()] = m.group(2).lower()

        png_entries = [n for n in names if n.lower().endswith(".png") and "/drawable" in n.lower()]

        for app in apps:
            pkg = app["package"].lower()
            app_id = app["id"]
            target_drawable = drawable_map.get(pkg, app_id)

            matches = [
                n for n in png_entries
                if Path(n).stem.lower() in (target_drawable, app_id, pkg.replace(".", "_"))
            ]
            if not matches:
                continue
            # Prefer highest density (nodpi / xxxhdpi / xxhdpi)
            matches.sort(key=lambda p: (
                0 if "nodpi" in p else 1 if "xxxhdpi" in p else 2 if "xxhdpi" in p else 3
            ))
            data = zf.read(matches[0])
            (out_dir / f"{app_id}.png").write_bytes(data)
            print(f"  [+] {matches[0]} -> custom_icons/{style}/{app_id}.png")
            imported += 1

    return imported


def main() -> None:
    parser = argparse.ArgumentParser(description="Import custom PNGs or Icon Pack APK into KernelSU dark icons project")
    parser.add_argument("--style", required=True, choices=["oneui_dark", "ios27_dark"], help="Target icon style")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--from-dir", type=Path, help="Directory of PNG icons")
    group.add_argument("--from-apk", type=Path, help="Android Icon Pack APK")
    args = parser.parse_args()

    apps = load_apps()
    if args.from_dir:
        count = import_from_dir(args.from_dir, args.style, apps)
    else:
        count = import_from_apk(args.from_apk, args.style, apps)

    print(f"Imported {count} custom icon(s) for '{args.style}'.")
    print("Run `python tools/generate_starter_icons.py` then `python tools/build_module.py` to rebuild.")


if __name__ == "__main__":
    main()
