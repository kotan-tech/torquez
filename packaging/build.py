"""Build a portable, install-free desktop bundle with PyInstaller.

usage: python packaging/build.py v0.0.1
"""
from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


DESKTOP = """[Desktop Entry]
Type=Application
Name=torquez
GenericName=Car simulator
Comment=See, understand and design every part of a car
Exec=torquez
Icon=torquez
Categories=Education;Science;Engineering;
Terminal=false
"""

APPRUN = """#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/usr/bin/torquez/torquez" "$@"
"""


def appimage(folder: Path, target: Path, version: str) -> None:
    """Wrap the PyInstaller folder into an AppImage with appimagetool."""
    appdir = ROOT / "build-pi" / "torquez.AppDir"
    shutil.rmtree(appdir, ignore_errors=True)
    (appdir / "usr" / "bin").mkdir(parents=True)
    shutil.copytree(folder, appdir / "usr" / "bin" / "torquez")
    (appdir / "torquez.desktop").write_text(DESKTOP, encoding="utf-8")
    shutil.copy(ROOT / "packaging" / "torquez.png", appdir / "torquez.png")
    icons = appdir / "usr" / "share" / "icons" / "hicolor" / "512x512" / "apps"
    icons.mkdir(parents=True)
    shutil.copy(ROOT / "packaging" / "torquez.png", icons / "torquez.png")
    run = appdir / "AppRun"
    run.write_text(APPRUN, encoding="utf-8")
    run.chmod(0o755)
    tool = ROOT / "build-pi" / "appimagetool"
    if not tool.exists():
        url = "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"
        subprocess.run(["curl", "-fsSL", "-o", str(tool), url], check=True)
        tool.chmod(0o755)
    env = dict(__import__("os").environ, APPIMAGE_EXTRACT_AND_RUN="1", ARCH="x86_64", VERSION=version)
    subprocess.run([str(tool), "--no-appstream", str(appdir), str(target)], check=True, env=env)
    target.chmod(0o755)


def main() -> int:
    version = (sys.argv[1] if len(sys.argv) > 1 else "dev").lstrip("v")
    system = {"Windows": "windows", "Darwin": "macos"}.get(platform.system(), "linux")
    arch = platform.machine().lower().replace("amd64", "x86_64")
    out = ROOT / "dist-portable"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    name = "torquez"
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--name", name,
           "--paths", str(ROOT / "src"), "--collect-submodules", "torquez",
           "--add-data", f"{ROOT / 'src' / 'torquez' / 'ui' / 'assets'}{__import__('os').pathsep}torquez/ui/assets",
           "--exclude-module", "PySide6.QtWebEngineCore", "--exclude-module", "PySide6.Qt3DCore",
           "--exclude-module", "PySide6.QtMultimedia", "--exclude-module", "PySide6.QtQuick",
           "--distpath", str(ROOT / "build-pi" / "dist"), "--workpath", str(ROOT / "build-pi" / "work"),
           "--specpath", str(ROOT / "build-pi")]
    if system == "macos":
        cmd += ["--windowed"]
    elif system == "windows":
        cmd += ["--windowed", "--onefile"]
    # Linux: a one-folder build that becomes the AppImage's usr/bin
    cmd.append(str(ROOT / "packaging" / "torquez_app.py"))
    subprocess.run(cmd, check=True)
    dist = ROOT / "build-pi" / "dist"
    stem = f"torquez-{version}-{system}-{arch}"
    if system == "windows":
        shutil.copy(dist / f"{name}.exe", out / f"{stem}.exe")
    elif system == "macos":
        shutil.make_archive(str(out / stem), "zip", dist, f"{name}.app")
    else:
        appimage(dist / name, out / f"{stem}.AppImage", version)
    for f in out.iterdir():
        print(f)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
