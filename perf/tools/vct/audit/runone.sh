#!/bin/sh
# runone.sh <name> <zone ff or "orig">  -> /home/user/work/cal/run_<name> (36 fixed views, HD off)
N=$1; Z=$2; W=/home/user/work; D=/root/.local/share/Vita3K/Vita3K/ux0/data/bo1zombies
[ "$Z" = orig ] && Z=$W/kino_orig.ff
cp $Z $D/zone/Common/zombie_theater.ff
APP=/root/.local/share/Vita3K/Vita3K/ux0/app/BOZB00051/bench/cmdline.txt
cat > $APP <<EOT
+set bo1_zombies 1 +set bo1_headless_client 1 +set com_maxfps 60 +set ragdoll_enable 0 +set cg_mod_asyncServer 1 +set sm_enable 0 +set r_depthPrepass 0 +set bo1_mod_ailod 0 +set r_lodScaleRigid 2 +set r_lodScaleSkinned 2 +set r_gfxopt_dynamic_foliage 0
+set bo1_mod_svfast 0
+set bo1_mod_scriptperf 0
+set bo1_frameperf 1
+set bo1_native_prof 1
+set fs_mods bench +set bo1_vita_pb 8 +set ui_vita_session 1 +set ui_vita_sel_map zombie_theater +devmap zombie_theater
EOT
rm -f $D/user_*.bmp $D/main/games_mp.log
cd /home/user/r
V3K=/root/v3k/squashfs-root OUT=$W/cal/run_$N sh perf/tools/vita3k_run.sh BOZB00051 330 "+set r_vita_quality 0 +set bench_plan lshots +set lshot_hold 6 +set bench_quit 1" 2 > $W/cal/run_$N.out 2>&1
cp $D/main/games_mp.log $W/cal/run_$N/ 2>/dev/null
python3 $W/pr11/pick.py $W/cal/run_$N $W/cal/views_$N > $W/cal/pick_$N.txt 2>&1
