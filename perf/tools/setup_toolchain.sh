#!/bin/sh
# Installs a working PS Vita toolchain: VitaSDK + vitaGL (+ vitaShaRK, math-neon, SceShaccCgExt header) and optional vitaGL variants.
# Usage:  sh setup_toolchain.sh [TC_DIR]        (default TC_DIR=$HOME/tc)   needs: curl git make gcc bzip2, network to github.com
# Result: $TC/vitasdk (SDK), $TC/src/* (library sources), $TC/vgl/{stock,fast}/libvitaGL.a, and $TC/env.sh to source before building.
# Versions are the ones the Frostfall Blocks project was built and device-tested with.
set -e
TC=${1:-$HOME/tc}; mkdir -p "$TC/src" "$TC/vgl"; TC=$(cd "$TC" && pwd)
SDK_URL=https://github.com/vitasdk/autobuilds/releases/download/master-linux-v2.540/vitasdk-x86_64-linux-gnu-2026-05-24_12-05-02.tar.bz2
VGL_REV=a226645; SHARK_REV=df24065; NEON_REV=0faab81; SHACC_REV=1021923
say() { printf '\n== %s\n' "$*"; }
if [ ! -x "$TC/vitasdk/bin/arm-vita-eabi-gcc" ]; then
  say "VitaSDK (autobuild master-linux-v2.540, about 110 MB)"
  curl -fL --retry 3 -o "$TC/vsdk.tar.bz2" "$SDK_URL"
  tar -xjf "$TC/vsdk.tar.bz2" -C "$TC"          # creates $TC/vitasdk
fi
export VITASDK="$TC/vitasdk" PATH="$TC/vitasdk/bin:$PATH"
fetch() { # name url rev
  [ -d "$TC/src/$1/.git" ] || git clone -q "$2" "$TC/src/$1"
  git -C "$TC/src/$1" checkout -q "$3"
}
say "library sources"
fetch vitaGL        https://github.com/Rinnegatamante/vitaGL.git        $VGL_REV
fetch vitaShaRK     https://github.com/Rinnegatamante/vitaShaRK.git     $SHARK_REV
fetch math-neon     https://github.com/Rinnegatamante/math-neon.git     $NEON_REV
fetch SceShaccCgExt https://github.com/Rinnegatamante/SceShaccCgExt.git $SHACC_REV
say "SceShaccCgExt header (vitaGL includes it)"
cp "$TC/src/SceShaccCgExt/include/shacccg_ext.h" "$VITASDK/arm-vita-eabi/include/"
say "math-neon, vitaShaRK (compiler warnings hidden)"
make -C "$TC/src/math-neon" install >/dev/null 2>&1
make -C "$TC/src/vitaShaRK" install >/dev/null 2>&1
build_vgl() { # variant make-args
  d="$TC/vgl/work_$1"; rm -rf "$d"; mkdir -p "$d" "$TC/vgl/$1"; cp -r "$TC/src/vitaGL/." "$d/"
  (cd "$d" && make clean >/dev/null 2>&1; make -j"$(nproc)" $2 >/dev/null) && cp "$d/libvitaGL.a" "$TC/vgl/$1/libvitaGL.a"
  echo "built vitaGL $1 ($2)"
}
say "vitaGL: stock and TEXTURES_SPEEDHACK variants"
build_vgl stock ""
build_vgl fast "TEXTURES_SPEEDHACK=1"
cp "$TC/vgl/stock/libvitaGL.a" "$VITASDK/arm-vita-eabi/lib/libvitaGL.a"          # default link = stock
cp "$TC/src/vitaGL/source/vitaGL.h" "$VITASDK/arm-vita-eabi/include/"
cat > "$TC/env.sh" <<EOT
export VITASDK=$TC/vitasdk
export PATH=\$VITASDK/bin:\$PATH
export VGL_STOCK=$TC/vgl/stock VGL_FAST=$TC/vgl/fast    # use -L\$VGL_FAST to link the in-place texture upload build
EOT
say "done. Run:  . $TC/env.sh   then build the template:  make -C <skill>/template"
