#!/bin/sh
# Vita3K smoke test (functional only - Vita3K frame rates say nothing about the real Vita).
# Usage: sh vita3k_smoke.sh <app.vpk> <TITLE_ID> [seconds]   -> prints the app's own console lines and a verdict
# Needs: perf/tools/setup_vita3k.sh done (Vita3K AppImage extracted to $V3K, lavapipe Vulkan, Xvfb).
# Without game data (Activision files, never in the cloud) BO1 Zombies stops at "Could not find zone": reaching that
# line means the eboot loaded, every import resolved, the command line was read and the engine initialised.
set -u
VPK=$1; TID=$2; SECS=${3:-60}
V3K=${V3K:-$HOME/v3k/squashfs-root}
FS=$HOME/.local/share/Vita3K/Vita3K
OUT=${OUT:-/tmp/v3k_$TID}; mkdir -p "$OUT"
export XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/tmp/xdg}; mkdir -p -m 700 "$XDG_RUNTIME_DIR"
rm -rf "$FS/ux0/app/$TID"
timeout "$SECS" xvfb-run -a -s "-screen 0 1280x720x24" "$V3K/AppRun" --frontend sdl -B Vulkan "$VPK" > "$OUT/vita3k.log" 2>&1
echo "vita3k exit $?"
sed -n 's/.*export_sceClibPrintf\]: //p' "$OUT/vita3k.log" | grep -v '^$' > "$OUT/app_console.txt"
cp "$FS"/ux0/data/bo1zombies/bo1_*.log "$OUT/" 2>/dev/null
grep -E 'installed successfully|Booting game|The app exited' "$OUT/vita3k.log" | sed 's/^\[[^]]*\] //'
grep -E 'command line:|clocks:|free user memory|zone pool|Com_ERROR' "$OUT/app_console.txt" | cut -c1-400
ls -la "$OUT"
if grep -q 'Could not find zone' "$OUT/app_console.txt"; then echo "VERDICT: PASS (engine init reached the game-data load)"; else echo "VERDICT: CHECK $OUT/vita3k.log"; fi
