#!/bin/sh
# The SMART DRAW DISTANCE and EFFECTS modifiers share their scripts (identical copy in each mod, as the other presets do).
# Edit them in mods/smartdist and run this to copy them to mods/fxmoderate and mods/fxaggressive.
set -e
M=$(dirname "$0")/../../../converter/data/vita/mods
for d in fxmoderate fxaggressive; do
  rm -rf "$M/$d/clientscripts" "$M/$d/maps/perflock"
  cp -r "$M/smartdist/clientscripts" "$M/$d/"
  cp -r "$M/smartdist/maps/perflock" "$M/$d/maps/"
done
md5sum "$M"/*/clientscripts/fxthin/_fxthin.csc
