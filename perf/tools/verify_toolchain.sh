#!/bin/sh
# End-to-end check of the cloud toolchain: SDK compile + vitaGL link + VPK pack, BENCH VPK build, Vita3K smoke tests.
# Usage: sh verify_toolchain.sh <release_or_sprint_circle.vpk>    (after setup_toolchain.sh and setup_vita3k.sh)
set -e
HERE=$(cd "$(dirname "$0")" && pwd); TC=${TC:-$HOME/tc}; . "$TC/env.sh"
BASE=$1; OUT=${OUT:-/tmp/bo1perf_verify}; mkdir -p "$OUT"
echo "== SDK: $(arm-vita-eabi-gcc --version | head -1)"; head -1 "$VITASDK/version_info.txt"
echo "== minimal vitaGL app -> VPK (stock and TEXTURES_SPEEDHACK vitaGL)"
rm -rf "$OUT/sdk_check"; cp -r "$HERE/../sdk_check" "$OUT/sdk_check"
make -s -C "$OUT/sdk_check" >/dev/null && ls -l "$OUT/sdk_check"/*.vpk
make -s -C "$OUT/sdk_check" clean >/dev/null; make -s -C "$OUT/sdk_check" VGL="$VGL_FAST" >/dev/null && echo "speedhack link ok"
echo "== BENCH VPK"
python3 "$HERE/make_bench_vpk.py" "$BASE" "$OUT/bo1zombies-BENCH.vpk"
echo "== analyzer self-test (synthetic log from the eboot's own formats)"
unzip -o -q "$BASE" eboot.bin -d "$OUT/base" && python3 "$HERE/selftest_analyzer.py" "$OUT/base/eboot.bin" "$OUT/selftest" | tail -1
echo "== Vita3K: template, baseline, BENCH"
OUT=$OUT/v3k_tmpl sh "$HERE/vita3k_smoke.sh" "$OUT/sdk_check/template.vpk" TMPL00001 30 | grep -E 'installed|Booting|exited|VERDICT' || true
OUT=$OUT/v3k_base sh "$HERE/vita3k_smoke.sh" "$BASE" BOZM00001 60 | grep -E 'command line|VERDICT'
OUT=$OUT/v3k_bench sh "$HERE/vita3k_smoke.sh" "$OUT/bo1zombies-BENCH.vpk" BOZB00001 60 | grep -E 'command line|bo1_perf|VERDICT'
