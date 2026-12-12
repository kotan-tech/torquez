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
           "--exclude-module", "PySide6.QtWebEngineCore", "--exclude-module", "PySide6.Qt3DCore",
           "--exclude-module", "PySide6.QtMultimedia", "--exclude-module", "PySide6.QtQuick",
           "--distpath", str(ROOT / "build-pi" / "dist"), "--workpath", str(ROOT / "build-pi" / "work"),
           "--specpath", str(ROOT / "build-pi")]
    if system == "macos":
        cmd += ["--windowed"]
    elif system == "windows":
        cmd += ["--windowed", "--onefile"]
    else:
        cmd += ["--onefile"]
    cmd.append(str(ROOT / "packaging" / "torquez_app.py"))
    subprocess.run(cmd, check=True)
    dist = ROOT / "build-pi" / "dist"
    stem = f"torquez-{version}-{system}-{arch}"
    if system == "windows":
        shutil.copy(dist / f"{name}.exe", out / f"{stem}.exe")
    elif system == "macos":
        shutil.make_archive(str(out / stem), "zip", dist, f"{name}.app")
    else:
        target = out / stem
        shutil.copy(dist / name, target)
        target.chmod(0o755)
        shutil.make_archive(str(out / stem), "gztar", out, stem)
        target.unlink()
    for f in out.iterdir():
        print(f)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
