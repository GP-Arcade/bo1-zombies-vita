#!/bin/sh
# runviews.sh <name> "<extra cmdline>" : all 36 views, harness shot every 2 s
N=$1; EXTRA=$2
/home/user/work/run.sh /tmp/views_$N 330 2 "+set bench_plan lshots +set lshot_hold 6 +set bench_quit 1 $EXTRA" > /tmp/views_$N.out 2>&1
