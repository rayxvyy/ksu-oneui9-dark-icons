#!/usr/bin/env python3
"""
Compile all RRO overlay APKs (via Android SDK aapt2 + apksigner) and package
the flashable KernelSU module zip: dist/OneUI9-DarkIcons-KSU.zip

Usage:
  python tools/build_module.py                  # Full build (compiles + signs RRO APKs + zips module)
  python tools/build_module.py --package-only   # Packages module zip without recompiling APKs (dry-run / test)
  python tools/build_module.py --sdk /path/to/android-sdk
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "apps.json"
OVERLAYS_SRC = ROOT / "overlays_src"
MODULE_DIR = ROOT / "module"
OVERLAY_OUT = MODULE_DIR / "system" / "product" / "overlay"
BUILD_TMP = ROOT / "build"
DIST_DIR = ROOT / "dist"
KEYSTORE_PATH = BUILD_TMP / "rro-release.jks"


def find_android_tools(sdk_override: str | None) -> tuple[Path, Path, Path, Path] | None:
    candidates: list[Path] = []
    if sdk_override:
        candidates.append(Path(sdk_override))
    for env_var in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        val = os.environ.get(env_var)
        if val:
            candidates.append(Path(val))
    if os.name == "nt":
        local_app = os.environ.get("LOCALAPPDATA")
        if local_app:
            candidates.append(Path(local_app) / "Android" / "Sdk")
    else:
        candidates.extend([
            Path.home() / "Android" / "Sdk",
            Path("/usr/local/lib/android/sdk"),
            Path("/opt/android-sdk"),
        ])

    for sdk in candidates:
        bt_root = sdk / "build-tools"
        pl_root = sdk / "platforms"
        if not bt_root.is_dir() or not pl_root.is_dir():
            continue
        bt_versions = sorted([p for p in bt_root.iterdir() if p.is_dir()], reverse=True)
        pl_versions = sorted([p for p in pl_root.iterdir() if p.is_dir()], reverse=True)
        if not bt_versions or not pl_versions:
            continue

        ext = ".exe" if os.name == "nt" else ""
        bat = ".bat" if os.name == "nt" else ""
        aapt2 = bt_versions[0] / f"aapt2{ext}"
        zipalign = bt_versions[0] / f"zipalign{ext}"
        apksigner = bt_versions[0] / f"apksigner{bat}"
        android_jar = pl_versions[0] / "android.jar"
        if aapt2.exists() and apksigner.exists() and android_jar.exists():
            return aapt2, zipalign, apksigner, android_jar
    return None


def ensure_keystore() -> Path:
    BUILD_TMP.mkdir(parents=True, exist_ok=True)
    if KEYSTORE_PATH.exists():
        return KEYSTORE_PATH
    keytool = shutil.which("keytool")
    if not keytool:
        raise RuntimeError("`keytool` not found on PATH. Install a JDK (e.g., Temurin 17+).")
    subprocess.run(
        [
            keytool,
            "-genkeypair",
            "-v",
            "-keystore", str(KEYSTORE_PATH),
            "-storepass", "oneui9dark",
            "-keypass", "oneui9dark",
            "-alias", "oneui9rro",
            "-keyalg", "RSA",
            "-keysize", "2048",
            "-validity", "10000",
            "-dname", "CN=OneUI9 Dark Icons, OU=KernelSU, O=Community, L=Global, S=Global, C=US",
        ],
        check=True,
    )
    return KEYSTORE_PATH


def compile_overlay(
    src_dir: Path,
    out_apk: Path,
    aapt2: Path,
    zipalign: Path,
    apksigner: Path,
    android_jar: Path,
    keystore: Path,
) -> None:
    work = BUILD_TMP / "work" / out_apk.stem
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)

    res_zip = work / "res.zip"
    unsigned_apk = work / "unsigned.apk"
    aligned_apk = work / "aligned.apk"

    subprocess.run(
        [str(aapt2), "compile", "--dir", str(src_dir / "res"), "-o", str(res_zip)],
        check=True,
    )
    subprocess.run(
        [
            str(aapt2),
            "link",
            "-I", str(android_jar),
            "--manifest", str(src_dir / "AndroidManifest.xml"),
            "-o", str(unsigned_apk),
            str(res_zip),
        ],
        check=True,
    )
    if zipalign.exists():
        subprocess.run(
            [str(zipalign), "-f", "-p", "4", str(unsigned_apk), str(aligned_apk)],
            check=True,
        )
    else:
        shutil.copy2(unsigned_apk, aligned_apk)

    out_apk.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            str(apksigner),
            "sign",
            "--ks", str(keystore),
            "--ks-pass", "pass:oneui9dark",
            "--key-pass", "pass:oneui9dark",
            "--ks-key-alias", "oneui9rro",
            "--v2-signing-enabled", "true",
            "--v3-signing-enabled", "true",
            "--out", str(out_apk),
            str(aligned_apk),
        ],
        check=True,
    )


def normalize_lf_files() -> None:
    lf_exts = {".sh", ".prop", ".conf", ".json", ".html", ".css", ".js", ".svg"}
    for path in MODULE_DIR.rglob("*"):
        if path.is_file() and (path.suffix in lf_exts or path.name == "module.prop"):
            raw = path.read_bytes()
            if b"\r\n" in raw:
                path.write_bytes(raw.replace(b"\r\n", b"\n"))


def package_zip() -> Path:
    normalize_lf_files()
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = DIST_DIR / "OneUI9-DarkIcons-KSU.zip"
    if zip_path.exists():
        zip_path.unlink()

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(MODULE_DIR.rglob("*")):
            if file_path.is_dir():
                continue
            rel = file_path.relative_to(MODULE_DIR).as_posix()
            # Store APKs uncompressed for optimal Android overlayfs mounting
            compress = zipfile.ZIP_STORED if file_path.suffix == ".apk" else zipfile.ZIP_DEFLATED
            info = zipfile.ZipInfo(rel)
            info.compress_type = compress
            if file_path.suffix == ".sh":
                info.external_attr = 0o755 << 16
            else:
                info.external_attr = 0o644 << 16
            zf.writestr(info, file_path.read_bytes())

    return zip_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build One UI 9 Dark Icons KernelSU module")
    parser.add_argument("--sdk", default=None, help="Path to Android SDK directory")
    parser.add_argument("--package-only", action="store_true", help="Skip APK compilation and only package the module zip")
    args = parser.parse_args()

    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    styles = cfg["styles"]
    apps = cfg["apps"]

    # Sync apps.json into module/config/apps.json so WebUI & shell scripts read the same catalog
    mod_cfg = MODULE_DIR / "config" / "apps.json"
    mod_cfg.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(CONFIG_PATH, mod_cfg)

    if not args.package_only:
        tools = find_android_tools(args.sdk)
        if not tools:
            print(
                "ERROR: Android SDK build-tools (aapt2, apksigner) and platforms/android-*/android.jar were not found.\n"
                "Options:\n"
                "  1. Push this repo to GitHub — .github/workflows/build-ksu-module.yml compiles all 32 signed RRO APKs automatically!\n"
                "  2. Install Android SDK Command-line Tools + JDK 17 locally, set ANDROID_HOME, and re-run.\n"
                "  3. Run `python tools/build_module.py --package-only` to test packaging the module skeleton without APKs.",
                file=sys.stderr,
            )
            sys.exit(2)

        aapt2, zipalign, apksigner, android_jar = tools
        keystore = ensure_keystore()
        print(f"Using aapt2: {aapt2}")
        print(f"Using android.jar: {android_jar}")

        if OVERLAY_OUT.exists():
            shutil.rmtree(OVERLAY_OUT)
        OVERLAY_OUT.mkdir(parents=True, exist_ok=True)

        count = 0
        for style_id in styles:
            for app in apps:
                app_id = app["id"]
                src_dir = OVERLAYS_SRC / style_id / app_id
                if not src_dir.exists():
                    raise RuntimeError(f"Missing overlay source {src_dir}. Run tools/generate_starter_icons.py first.")
                apk_name = f"OneUI9Icons_{style_id}_{app_id}.apk"
                compile_overlay(src_dir, OVERLAY_OUT / apk_name, aapt2, zipalign, apksigner, android_jar, keystore)
                count += 1
        print(f"Compiled and signed {count} RRO overlay APKs into {OVERLAY_OUT}")

    out_zip = package_zip()
    print(f"Packaged KernelSU module zip: {out_zip}")


if __name__ == "__main__":
    main()
