#!/bin/sh
# Vita3K functional / crash check with the user's real game data (never for speed numbers: Vita3K
# emulates the GPU in software here, so its frame times say nothing about a real Vita).
#
# Usage: sh vita3k_run.sh <TITLE_ID> <seconds> [extra cmdline] [screenshot every N s]
#   e.g. sh vita3k_run.sh BOZB00001 900 "+set fs_mods bench +set ui_vita_session 1 +set ui_vita_sel_map zombie_theater +devmap zombie_theater" 30
# The app must already be installed in Vita3K (vita3k_smoke.sh installs a VPK) and the game data must be
# in $FS/ux0/data/bo1zombies, with libshacccg.suprx in $FS/ur0/data (see BENCHMARK_PROTOCOL.md, Vita3K section).
# The extra cmdline is appended to the app's bench/cmdline.txt for this run only (BENCH apps), so the game
# boots straight into a map with a modifier, as the front end's own relaunch does
# ("+set fs_mods <mod> +set ui_vita_session 1 +set ui_vita_sel_map <map> +devmap <map>").
# Output in $OUT: vita3k.log, app_console.txt (the game's printf), bo1_perf.log, shots/*.png, verdict.txt.
set -u
TID=$1; SECS=$2; EXTRA=${3:-}; SHOT=${4:-30}
V3K=${V3K:-/home/user/v3k/squashfs-root}
FS=${FS:-/root/.local/share/Vita3K/Vita3K}
OUT=${OUT:-/tmp/v3k_run_$TID}; rm -rf "$OUT"; mkdir -p "$OUT/shots"
export XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/tmp/xdg}; mkdir -p -m 700 "$XDG_RUNTIME_DIR"
CMD="$FS/ux0/app/$TID/bench/cmdline.txt"
if [ -n "$EXTRA" ]; then
  [ -f "$CMD" ] || { echo "no $CMD (only BENCH apps take an extra cmdline)"; exit 2; }
  cp "$CMD" "$OUT/cmdline.orig.txt"; printf '\n%s\n' "$EXTRA" >> "$CMD"
fi
touch "$OUT/.start"
DISP=:${DISP:-77}
Xvfb $DISP -screen 0 1280x720x24 >/dev/null 2>&1 & XPID=$!
sleep 2
DISPLAY=$DISP "$V3K/AppRun" --frontend sdl -B Vulkan -r "$TID" > "$OUT/vita3k.log" 2>&1 & VPID=$!
t=0
while [ $t -lt "$SECS" ] && kill -0 $VPID 2>/dev/null; do
  sleep "$SHOT"; t=$((t + SHOT))
  DISPLAY=$DISP import -window root "$OUT/shots/t$(printf %04d $t).png" 2>/dev/null
done
kill $VPID 2>/dev/null; sleep 2; kill -9 $VPID 2>/dev/null; kill $XPID 2>/dev/null
[ -n "$EXTRA" ] && cp "$OUT/cmdline.orig.txt" "$CMD"
sed -n 's/.*export_sceClibPrintf\]: //p' "$OUT/vita3k.log" | grep -v '^$' > "$OUT/app_console.txt"
find "$FS/ux0/data/bo1zombies" -maxdepth 1 -name "*.log" -newer "$OUT/.start" -exec cp {} "$OUT/" \;
{
  echo "ran ${t}s of ${SECS}s"
  if [ $t -lt "$SECS" ]; then echo "EMULATOR/APP EXITED EARLY"; fi
  grep -aE 'Com_ERROR|Script runtime error|script compile error|ERROR: Bad|Unhandled|Sys_Error|abort|crash' "$OUT/app_console.txt" | grep -v 'is missing' | head -20
  grep -aE 'Abort|exception|Unimplemented|crash' "$OUT/vita3k.log" | sed 's/^\[[^]]*\] //' | sort | uniq -c | sort -rn | head -10
  grep -aE 'BO1_BENCH' "$OUT/app_console.txt" | tail -3
  grep -a 'BO1_FRAMEPERF' "$OUT/app_console.txt" | tail -1 | cut -c1-120
} > "$OUT/verdict.txt"
cat "$OUT/verdict.txt"; ls "$OUT/shots" | tail -3
