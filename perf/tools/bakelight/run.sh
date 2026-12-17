#!/bin/sh
# usage: run.sh <outdir> <secs> <shot interval> "<extra cmdline>"
OUT=$1; SECS=$2; SHOT=$3; EXTRA=$4
APP=/root/.local/share/Vita3K/Vita3K/ux0/app/BOZB00051/bench/cmdline.txt
cat > $APP <<EOF
+set bo1_zombies 1 +set bo1_headless_client 1 +set com_maxfps 60 +set ragdoll_enable 0 +set cg_mod_asyncServer 1 +set sm_enable 0 +set r_depthPrepass 0 +set bo1_mod_ailod 0 +set r_lodScaleRigid 2 +set r_lodScaleSkinned 2 +set r_gfxopt_dynamic_foliage 0
+set bo1_mod_svfast 0
+set bo1_mod_scriptperf 0
+set bo1_frameperf 1
+set bo1_native_prof 1
+set fs_mods bench +set bo1_vita_pb 8 +set ui_vita_session 1 +set ui_vita_sel_map zombie_theater +devmap zombie_theater
$EXTRA
EOF
rm -f /root/.local/share/Vita3K/Vita3K/ux0/data/bo1zombies/user_*.bmp /root/.local/share/Vita3K/Vita3K/ux0/data/bo1zombies/main/games_mp.log
cd /home/user/bo1-zombies-vita
V3K=/home/user/v3k/squashfs-root OUT=$OUT sh perf/tools/vita3k_run.sh BOZB00051 $SECS "" $SHOT
mkdir -p $OUT/bmp; cp /root/.local/share/Vita3K/Vita3K/ux0/data/bo1zombies/user_*.bmp $OUT/bmp/ 2>/dev/null
cp /root/.local/share/Vita3K/Vita3K/ux0/data/bo1zombies/main/games_mp.log $OUT/ 2>/dev/null
