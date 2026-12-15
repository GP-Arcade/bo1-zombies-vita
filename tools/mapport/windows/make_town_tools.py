"""make_town_tools.py - puts the Town tools together as one folder and a dated zip, the way Gisel downloads them:

    python tools/mapport/windows/make_town_tools.py OUT_DIR

writes OUT_DIR/town-tools/ (every file flat, steps/ beside them) and OUT_DIR/vita-town-tools-<date>_<time>.zip.
TOOLS_VERSION.txt in the folder names the date, time (UTC) and commit, and every report's first line repeats it.
"""
import datetime
import os
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(os.path.dirname(HERE))
REPO = os.path.dirname(TOOLS)
FILES = {
    "builder": ["build_area.py", "build_area_selftest.py", "build_testroom.py", "check_area.py",
                "check_area_selftest.py", "coll_dump.py", "path_dump.py", "paths.py", "patch_scripts.py", "script_find.py", "testroom_selftest.py",
                "zw.py"],
    "mapport": ["add_props.py", "add_props_selftest.py", "cut_area.py", "lzo1x.py", "objmesh.py", "t6_export.py",
                "t6_export_selftest.py", "t6_textures.py", "t6_textures_selftest.py", "tools_version.py"],
    "mapport/windows": ["RUN_ALL.bat", "settings.bat", "COLLECT_FOR_CLAUDE.bat", "USE_NORMAL_TOWN.bat",
                        "USE_NUMBERS_TOWN.bat", "export_my_guns.bat", "my_guns.txt"],
    "../converter/zonereader": ["zr_load_gen.py", "zr_runtime.py"],
}
RENAMED = {"mapport/windows/TOWN_TOOLS_README.md": "README.md"}
STEPS = "mapport/windows/steps"


def main():
    out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    folder = os.path.join(out, "town-tools")
    if os.path.isdir(folder):
        shutil.rmtree(folder)
    os.makedirs(os.path.join(folder, "steps"))
    for sub, names in FILES.items():
        for n in names:
            shutil.copy2(os.path.join(TOOLS, sub, n), os.path.join(folder, n))
    for src, n in RENAMED.items():
        shutil.copy2(os.path.join(TOOLS, src), os.path.join(folder, n))
    for n in sorted(os.listdir(os.path.join(TOOLS, STEPS))):
        shutil.copy2(os.path.join(TOOLS, STEPS, n), os.path.join(folder, "steps", n))
    now = datetime.datetime.now(datetime.timezone.utc)
    commit = subprocess.run(["git", "-C", REPO, "rev-parse", "--short", "HEAD"], capture_output=True,
                            text=True).stdout.strip() or "?"
    dirty = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--", "tools", "converter"],
                           capture_output=True, text=True).stdout.strip()
    version = "town-tools %s (commit %s%s)" % (now.strftime("%Y-%m-%d %H:%MZ"), commit, ", with changes" if dirty else "")
    with open(os.path.join(folder, "TOOLS_VERSION.txt"), "w", newline="\r\n") as f:
        f.write(version + "\n")
    zpath = os.path.join(out, "vita-town-tools-%s.zip" % now.strftime("%Y-%m-%d_%H%M"))
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _dirs, names in os.walk(folder):
            for n in sorted(names):
                p = os.path.join(root, n)
                z.write(p, os.path.relpath(p, out))
    print(version)
    print(folder)
    print(zpath)


if __name__ == "__main__":
    main()
