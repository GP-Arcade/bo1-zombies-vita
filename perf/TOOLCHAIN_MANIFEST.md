# Toolchain manifest

Recorded 2026-12-08 in the cloud build environment. Reinstall with `perf/tools/setup_toolchain.sh` and
`perf/tools/setup_vita3k.sh`, then check everything with `perf/tools/verify_toolchain.sh <base.vpk>`.

## Build environment (cloud)

| Item | Value |
| --- | --- |
| OS / arch | Ubuntu 24.04.5 LTS, x86_64, kernel 6.18 (a Linux container, so there is no WSL to check) |
| CPU / RAM / disk | 4 vCPU Xeon 2.1 GHz, 15 GB, about 60 GB free |
| Permissions | root, passwordless sudo |
| Host compilers | gcc/g++ 13, clang, cmake, make, Python 3 (capstone 5.0.7, PyYAML, Pillow 13 installed with pip) |
| Network | HTTPS through a policy proxy. github.com works (releases, git). Sony's update host (`*.psv.update.playstation.net`) is **blocked**, so there is no PS Vita firmware or firmware fonts for Vita3K |
| Persistence | The container is temporary. Anything worth keeping goes in this repo or the project's shared files |
| Not reachable | Your PC and your Vita. Nothing on hardware can be run or checked from here |

## PS Vita SDK

| Component | Version | Source / check |
| --- | --- | --- |
| VitaSDK | autobuild `master-linux-v2.540` (the newest tag on 2026-12-08), built 2026-05-24 | `vitasdk-x86_64-linux-gnu-2026-05-24_12-05-02.tar.bz2`, MD5 `6cce66b6a54298ca3bed50fa07b24d26` |
| arm-vita-eabi-gcc | 15.2.0 | |
| vita-toolchain | 71f3789342f610a4eb3ba50fc33292c4900c6666 | `$VITASDK/version_info.txt` |
| vita-headers | e37621bf80f5140b567c96782f8dc369e1108e0f | (also the NID database used by `tools/re/`) |
| newlib | fbb8375870d799758e0b4358d2f1708781aa26a6 | |
| pthread-embedded | 63e1cd9152082d9ccb1b38d67a4caf975562fbeb | |
| vdpm | from the SDK (`vdpm taihen` installs the taiHEN headers and stubs for a future user plugin) | |
| vitaGL | a226645 (2026-11-30, upstream HEAD on 2026-12-08) | stock `libvitaGL.a` MD5 `6fa494102ab66a8a41428104580ce262`; `TEXTURES_SPEEDHACK=1` build MD5 `69190f8d272cf97328df71bf1dda86a7` |
| vitaShaRK | df24065 | |
| math-neon | 0faab81 | |
| SceShaccCgExt | 1021923 (header) | |

VitaSDK only ships rolling autobuilds (`master-linux-vN`); there is no separate "stable" channel. v2.540 is pinned
here because it was both the newest tag and the one the vitaGL setup was proven with.

### vitaGL and this game

**BO1 Zombies does not use vitaGL.** The eboot has no vitaGL code or strings. It imports 66 `SceGxm` functions
directly and draws through its own D3D9-to-GXM layer, plus a "native" renderer (`r_vita_native`) that skips the D3D9
layer (`perf/reference/eboot_imports.txt`). The eboot was built with a VitaSDK autobuild (newlib paths
`/__w/autobuilds/...`). vitaGL is installed and checked (a minimal app links against both builds and packs into a
VPK) for any separate tool or plugin, but there is nothing in the game to swap or instrument with it. Razor-style
GPU capture needs Sony's official SDK and devkit tools, which homebrew cannot use, so it is out of scope.

## Emulator

| Item | Value |
| --- | --- |
| Vita3K | v0.2.1 build 4545-418c5bb0 (continuous AppImage, MD5 `81a1125eca7fb9a51282decde848600a`), extracted, so no FUSE is needed |
| Headless | Xvfb plus Mesa lavapipe (software Vulkan, driver 26.0.8). The bundle has no software driver, so the setup script adds lavapipe's ICD |
| Firmware | **Not installed** (Sony's update host is blocked). Vita3K runs apps through HLE; a missing font package only gives a warning |
| Smoke test | `perf/tools/vita3k_smoke.sh <vpk> <TITLE_ID>` installs, boots, and keeps the app's console and log files |

What Vita3K showed on 2026-12-08:
- Release (Sprint on Circle) VPK BOZM00001: installs and boots. The engine starts up (clocks, 315 MB free, 289 MB
  zone pool, threads) and stops cleanly with `Could not find zone ...en_code_pre_gfx_mp.ff`, because the cloud has no
  game data (Activision files, which are never uploaded here). **PASS** at the level this environment allows.
- BENCH VPK BOZB00001: the same, plus it reads `app0:bench/cmdline.txt` (the profiling flags appear in the
  `command line:` line) and writes `ux0:data/bo1zombies/bo1_perf.log`. **PASS.**
- The minimal vitaGL app: installs, boots and compiles its first shaders, then crashes because
  `ur0:data/libshacccg.suprx` (Sony's runtime shader compiler, which comes from firmware) is missing. This is
  expected without firmware.
- Vita3K frame rates are never used as performance data.

Since 2026-12-08 (with the user's game data): config `resolution-multiplier: 0.5`, `v-sync: false`, one instance
at a time (two in parallel ran at ~4 fps). `vita3k_run.sh <TID> <secs> "<extra cmdline>" <shot s>` boots a BENCH app
straight into Kino with extra command-line words, takes screenshots and copies every new log. Useful extra words:
`+dvardump` (all dvars at ~20 s), mode-2 verify dvars (`bo1_mod_sectorlist 2` ...: exactness reports),
`bo1_vita_scrprof 1` (script profiler; its BO1_SCRFUNC table at start and BO1_SCRPOS samples at quit),
`bo1_entclassprof 1` (server entity loop by class), `r_vita_shadowdebug 1`, `bench_plan levers`, `bench_quit 1`.

## Debugging and profiling tools evaluated

| Tool | Verdict |
| --- | --- |
| **The game's own profiler** (built into the eboot) | **Used.** 5 s frame-pacing windows, GPU timing, render-stage and draw counters, server-frame breakdown, thread CPU, memory, a timeline with a dropped-event counter, and an in-run A/B mode. See PROFILING_ARCHITECTURE.md |
| VitaDebugger (zm2283145/VitaDebugger) | **Not usable now.** What exists is `libuvdb.a`, a GDB server that has to be compiled into the app (we have no source), and it needs kubridge plus an optional kernel plugin. Its profiler library (`libvitaprofiler`: zones, frame pacing, counters, GPU timing) is still only on the roadmap, and no license is shown. Look again if it ships |
| taiHEN user plugin (vdpm `taihen`) | Possible later as a **second, independent** measurement (hooking `sceDisplaySetFrameBuf` and `sceGxmEndScene` imports for frame pacing and memory sampling). It needs one line in `ur0:tai/config.txt` under `*BOZB00001` (user mode, this app only). Not needed for the first capture |
| vita-gprof, VitaDefiler, gxmdbg | Need source rebuilds (gprof) or are old or kernel-side; not used |
| Razor (Sony) | Official SDK only; not available |
