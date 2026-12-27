#!/usr/bin/env python3
"""
Compile the Vector/Xposed Dark Icon Engine APK (OneUI9DarkIconsEngine.apk)
using Android SDK (javac + d8 + aapt2 + zipalign + apksigner) and package
the flashable KernelSU module zip: dist/OneUI9-DarkIcons-KSU.zip
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "apps.json"
ENGINE_SRC = ROOT / "engine_src"
MODULE_DIR = ROOT / "module"
ENGINE_OUT = MODULE_DIR / "engine" / "OneUI9DarkIconsEngine.apk"
LEGACY_OVERLAY_DIR = MODULE_DIR / "system"
BUILD_TMP = ROOT / "build"
DIST_DIR = ROOT / "dist"
KEYSTORE_PATH = BUILD_TMP / "oneui9dark-release.jks"


def find_android_tools(sdk_override: str | None) -> tuple[Path, Path, Path, Path, Path] | None:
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
        d8 = bt_versions[0] / f"d8{bat}"
        zipalign = bt_versions[0] / f"zipalign{ext}"
        apksigner = bt_versions[0] / f"apksigner{bat}"
        android_jar = pl_versions[0] / "android.jar"
        if aapt2.exists() and d8.exists() and apksigner.exists() and android_jar.exists():
            return aapt2, d8, zipalign, apksigner, android_jar
    return None


def ensure_keystore() -> Path:
    BUILD_TMP.mkdir(parents=True, exist_ok=True)
    if KEYSTORE_PATH.exists():
        return KEYSTORE_PATH
    keytool = shutil.which("keytool")
    if not keytool:
        raise RuntimeError("`keytool` not found on PATH. Install JDK 17+.")
    subprocess.run(
        [
            keytool,
            "-genkeypair",
            "-v",
            "-keystore", str(KEYSTORE_PATH),
            "-storepass", "oneui9dark",
            "-keypass", "oneui9dark",
            "-alias", "rayxvyy",
            "-keyalg", "RSA",
            "-keysize", "2048",
            "-validity", "10000",
            "-dname", "CN=rayxvyy, OU=KernelSU, O=OneUI9DarkIcons, L=Global, S=Global, C=US",
        ],
        check=True,
    )
    return KEYSTORE_PATH


def compile_engine_apk(
    aapt2: Path,
    d8: Path,
    zipalign: Path,
    apksigner: Path,
    android_jar: Path,
    keystore: Path,
) -> None:
    work = BUILD_TMP / "engine"
    if work.exists():
        shutil.rmtree(work)
    classes_dir = work / "classes"
    dex_dir = work / "dex"
    classes_dir.mkdir(parents=True, exist_ok=True)
    dex_dir.mkdir(parents=True, exist_ok=True)

    # 1. Compile Java sources (engine + compile-only Xposed stubs)
    stub_files = [str(p) for p in (ENGINE_SRC / "stubs").rglob("*.java")]
    src_files = [str(p) for p in (ENGINE_SRC / "src").rglob("*.java")]

    # First compile stubs into a separate dir so they are NOT packaged into classes.dex
    stubs_out = work / "stubs_classes"
    stubs_out.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "javac",
            "--release", "11",
            "-cp", str(android_jar),
            "-d", str(stubs_out),
            *stub_files,
        ],
        check=True,
    )

    cp_sep = ";" if os.name == "nt" else ":"
    subprocess.run(
        [
            "javac",
            "--release", "11",
            "-cp", f"{android_jar}{cp_sep}{stubs_out}",
            "-d", str(classes_dir),
            *src_files,
        ],
        check=True,
    )

    # 2. Convert compiled .class files to classes.dex using d8
    class_files = [str(p) for p in classes_dir.rglob("*.class")]
    subprocess.run(
        [
            str(d8),
            "--min-api", "31",
            "--lib", str(android_jar),
            "--output", str(dex_dir),
            *class_files,
        ],
        check=True,
    )

    # 3. Compile resources & link base APK via aapt2
    res_zip = work / "res.zip"
    unsigned_apk = work / "unsigned.apk"
    aligned_apk = work / "aligned.apk"

    subprocess.run(
        [str(aapt2), "compile", "--dir", str(ENGINE_SRC / "res"), "-o", str(res_zip)],
        check=True,
    )
    subprocess.run(
        [
            str(aapt2),
            "link",
            "-I", str(android_jar),
            "--manifest", str(ENGINE_SRC / "AndroidManifest.xml"),
            "-A", str(ENGINE_SRC / "assets"),
            "-o", str(unsigned_apk),
            str(res_zip),
        ],
        check=True,
    )

    # 4. Inject classes.dex into the APK zip
    with zipfile.ZipFile(unsigned_apk, "a", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(dex_dir / "classes.dex", "classes.dex")

    # 5. Zipalign + sign with v2 & v3 schemes
    if zipalign.exists():
        subprocess.run(
            [str(zipalign), "-f", "-p", "4", str(unsigned_apk), str(aligned_apk)],
            check=True,
        )
    else:
        shutil.copy2(unsigned_apk, aligned_apk)

    ENGINE_OUT.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            str(apksigner),
            "sign",
            "--ks", str(keystore),
            "--ks-pass", "pass:oneui9dark",
            "--key-pass", "pass:oneui9dark",
            "--ks-key-alias", "rayxvyy",
            "--v2-signing-enabled", "true",
            "--v3-signing-enabled", "true",
            "--out", str(ENGINE_OUT),
            str(aligned_apk),
        ],
        check=True,
    )
    print(f"Compiled & signed Vector Dark Icon Engine APK: {ENGINE_OUT}")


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
            compress = zipfile.ZIP_STORED if file_path.suffix in (".apk", ".png") else zipfile.ZIP_DEFLATED
            info = zipfile.ZipInfo(rel)
            info.compress_type = compress
            info.external_attr = (0o755 if file_path.suffix == ".sh" else 0o644) << 16
            zf.writestr(info, file_path.read_bytes())

    return zip_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build One UI 9 Dark Icons v2.0.0 KernelSU module")
    parser.add_argument("--sdk", default=None, help="Path to Android SDK directory")
    parser.add_argument("--package-only", action="store_true", help="Skip APK compilation")
    args = parser.parse_args()

    # Clean up legacy v1 RRO overlay directory if present
    if LEGACY_OVERLAY_DIR.exists():
        shutil.rmtree(LEGACY_OVERLAY_DIR)

    mod_cfg = MODULE_DIR / "config" / "apps.json"
    mod_cfg.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(CONFIG_PATH, mod_cfg)

    if not args.package_only:
        tools = find_android_tools(args.sdk)
        if not tools:
            print("ERROR: Android SDK build-tools (aapt2, d8, apksigner) not found.", file=sys.stderr)
            sys.exit(2)
        aapt2, d8, zipalign, apksigner, android_jar = tools
        keystore = ensure_keystore()
        compile_engine_apk(aapt2, d8, zipalign, apksigner, android_jar, keystore)

    out_zip = package_zip()
    print(f"Packaged KernelSU module zip: {out_zip}")


if __name__ == "__main__":
    main()
