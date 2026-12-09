#!/bin/sh
# Put the user's own BO1 Zombies Vita data into Vita3K (cloud session). Game data is Activision content:
# it stays in the project files and the container, never in git or a published page.
# Usage: sh vita3k_gamedata.sh [dir with bo1zombies.zip.001..003] [libshacccg.suprx]
# Then: sh vita3k_smoke.sh <BENCH vpk> BOZB00001 150   (installs the app)
#       sh vita3k_run.sh BOZB00001 480 "+set fs_mods bench +set bo1_vita_pb 8 +set ui_vita_session 1 +set ui_vita_sel_map zombie_theater +devmap zombie_theater" 30
set -eu
SRC=${1:-/mnt/project-files}; SHACC=${2:-}
FS=${FS:-/root/.local/share/Vita3K/Vita3K}
TMP=${TMP:-/home/user/gamedata}; mkdir -p "$TMP" "$FS/ux0/data" "$FS/ur0/data"
cat "$SRC"/bo1zombies.zip.0* > "$TMP/bo1zombies.zip"
rm -rf "$FS/ux0/data/bo1zombies"
python3 -I - "$TMP/bo1zombies.zip" "$FS/ux0/data" <<'PY'
import sys, zipfile
z = zipfile.ZipFile(sys.argv[1])
for i in z.infolist():
    n = i.filename
    if n.endswith('.vpk') or n.endswith('.log'): continue
    assert '..' not in n and not n.startswith('/'), n
    z.extract(i, sys.argv[2])
PY
[ -n "$SHACC" ] && cp "$SHACC" "$FS/ur0/data/libshacccg.suprx"
ls "$FS/ur0/data/libshacccg.suprx" >/dev/null || echo "WARNING: no ur0:data/libshacccg.suprx (needed for shaders)"
rm -f "$TMP/bo1zombies.zip"
du -sh "$FS/ux0/data/bo1zombies"
