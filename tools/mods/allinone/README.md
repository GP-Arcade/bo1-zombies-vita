# ALL-IN-ONE modifier

One modifier folder (`mods/allinone`, and `mods/allinone_aggr` with EFFECTS: AGGRESSIVE) that runs what ZOMBIE HITS 4, DOUBLE TAP 2.0,
HARMLESS ROMERO / ASTRONAUT (each only on its map) and EFFECTS: MODERATE run, so the Play menu's 12 modifier slots go further.
The modifiers' own scripts are copied unchanged by `build.py`; only `_hooks.gsc` (from `_hooks.gsc.in`) and `vita_mod.txt` are new.

    python -I tools/mods/allinone/build.py <dir with the modifier folders> <out dir>

Tested in Vita3K (2026-12-10): Kino, Call of the Dead (Romero made harmless), Moon (Astronaut). Not on hardware.
