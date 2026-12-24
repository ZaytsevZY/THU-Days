"""Build from a clean checkout with requirements.txt and PyInstaller installed."""
import json
import platform
import shutil
import subprocess
import sys
import tempfile
from importlib.metadata import distributions
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
APP = DIST / "THU-Days"
WINDOWS = sys.platform == "win32"
MAC = sys.platform == "darwin"


def notices():
    shutil.copy2(ROOT / "LICENSE", APP)
    licenses = APP / "licenses"
    licenses.mkdir()
    (licenses / "credits.txt").write_text(
        "THU-Days https://github.com/ZaytsevZY/THU-Days (CC BY-NC-SA 4.0)\n"
        "Taoliyuan illustration adapted from Soramimi (CC BY-SA 4.0)\n"
        "https://commons.wikimedia.org/wiki/File:Taoliyuan_Restaurant_of_Tsinghua_University.JPG\n"
        "https://creativecommons.org/licenses/by-sa/4.0/\n", encoding="utf-8")
    shutil.copy2(ROOT / "static/d3-license.txt", licenses)
    for item in distributions():
        for f in item.files or ():
            if ".dist-info/" in str(f) and f.name.lower().startswith(("license", "copying", "notice")):
                target = licenses / item.name / Path(*f.parts[1:])
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item.locate_file(f), target)
    for path in (Path(sys.base_prefix) / "LICENSE.txt", Path(json.__file__).parents[1] / "LICENSE.txt"):
        if path.is_file():
            shutil.copy2(path, licenses / "Python.txt")
            break


def build():
    rows = json.loads((ROOT / "sample_dining.json").read_text(encoding="utf-8"))
    if any(set(row) != {"txdate", "txamt", "txname", "mername"} for row in rows):
        raise ValueError("Unexpected fields in the dining sample")
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--clean", "--noconfirm", "--onedir",
        "--name", APP.name, "--add-data", "static:static", "--add-data", "templates:templates",
        "--add-data", "sample_dining.json:.", "portable.py"
    ], cwd=ROOT, check=True)
    notices()
    system = {"win32": "Windows", "darwin": "macOS", "linux": "Linux"}[sys.platform]
    arch = {"x86_64": "x64", "amd64": "x64", "arm64": "arm64"}[platform.machine().lower()]
    name = f"THU-Days-{system}-{arch}"
    if MAC:
        archive = DIST / (name + ".zip")
        subprocess.run(["ditto", "-c", "-k", "--keepParent", "--norsrc", APP, archive], check=True)
    else:
        archive = Path(shutil.make_archive(str(DIST / name), "zip" if WINDOWS else "gztar", DIST, APP.name))
    # Test the actual archive from an unrelated working directory.
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "test folder"
        target.mkdir()
        if MAC:
            subprocess.run(["ditto", "-x", "-k", archive, target], check=True)
        else:
            shutil.unpack_archive(archive, target)
        executable = target / APP.name / ("THU-Days.exe" if WINDOWS else "THU-Days")
        subprocess.run([executable, "--self-test"], cwd=tmp, timeout=120, check=True)
    print(f"Verified {archive.name} ({archive.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build()
