#!/bin/sh
W=/home/user/work
for v in orig:orig v1_direct:$W/cal/v1_direct.ff v2_bounce:$W/cal/v2_bounce.ff v3_ao:$W/cal/v3_ao.ff v4_combined:$W/cal/v4_combined.ff; do
  sh $W/cal/runone.sh ${v%%:*} ${v#*:}
done
cp $W/kino_orig.ff /root/.local/share/Vita3K/Vita3K/ux0/data/bo1zombies/zone/Common/zombie_theater.ff
cp $W/pr11/_bench.gsc.installed /root/.local/share/Vita3K/Vita3K/ux0/data/bo1zombies/mods/bench/maps/bench/_bench.gsc
echo done > $W/cal/ALLDONE
