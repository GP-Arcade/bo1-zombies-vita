#!/bin/sh
# Installs Vita3K (continuous AppImage, extracted - no FUSE needed) for headless smoke tests on Linux x86_64.
# Usage: sh setup_vita3k.sh [DIR]   (default $HOME/v3k)  then: V3K=DIR/squashfs-root sh vita3k_smoke.sh <vpk> <TITLE_ID>
# Headless: Xvfb + Mesa lavapipe (software Vulkan). Firmware/fonts are NOT installed (Sony's update host is not
# reachable from the cloud sandbox): homebrew that needs libshacccg.suprx or firmware fonts stops early.
set -e
D=${1:-$HOME/v3k}; mkdir -p "$D"; cd "$D"
[ -f Vita3K.AppImage ] || curl -fsSL -o Vita3K.AppImage https://github.com/Vita3K/Vita3K/releases/download/continuous/Vita3K-x86_64.AppImage
chmod +x Vita3K.AppImage
[ -d squashfs-root ] || ./Vita3K.AppImage --appimage-extract >/dev/null
# the bundle only ships hardware Vulkan drivers: add the system's lavapipe (apt: mesa-vulkan-drivers, or /opt/lavapipe)
ICD=/opt/lavapipe/lvp_icd.json; [ -f $ICD ] || ICD=/usr/share/vulkan/icd.d/lvp_icd.x86_64.json
[ -f $ICD ] || { apt-get install -y -q mesa-vulkan-drivers xvfb fonts-dejavu-core >/dev/null; ICD=/usr/share/vulkan/icd.d/lvp_icd.x86_64.json; }
cp "$ICD" squashfs-root/share/vulkan/icd.d/
ln -sfn /usr/share/fonts squashfs-root/share/fonts
export XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/tmp/xdg}; mkdir -p -m 700 "$XDG_RUNTIME_DIR"
squashfs-root/AppRun --version | tail -1
# first-run config: no setup wizard, no update check, info-level log
timeout 20 xvfb-run -a squashfs-root/AppRun --help >/dev/null 2>&1 || true
C=$HOME/.config/Vita3K/config.yml
sed -i 's/^initial-setup: false/initial-setup: true/; s/^check-for-updates-mode: 1/check-for-updates-mode: 0/; s/^log-level: 0/log-level: 2/' "$C"
# with game data the software GPU is the bottleneck: half resolution and no v-sync give ~17 instead of ~10 fps, which
# keeps level time at real speed (below ~5 fps the server slows and a 1-cycle bench no longer fits its time limit).
# Run one Vita3K at a time for the same reason.
sed -i 's/^resolution-multiplier: 1$/resolution-multiplier: 0.5/; s/^v-sync: true/v-sync: false/' "$C"
echo "Vita3K ready in $D/squashfs-root"
