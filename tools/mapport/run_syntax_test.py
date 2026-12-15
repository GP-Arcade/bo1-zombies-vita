"""run_syntax_test.py - runs the whole syntax test (README step A) in one go.

    py -3 run_syntax_test.py [--game "C:\\path\\to\\Call of Duty Black Ops"] [--no-convert] [--no-compile] [--no-start]

Double-clicking run_syntax_test.bat does the same. Steps:
  1. writes the test map with syntax_test.py into .\\syntax_out
  2. copies its folders (map_source, texture_assets, source_data, model_export, mods) into the Black Ops folder.
     Every file it adds is named tz_syntax_test / tz_*, so nothing of yours is replaced.
  3. runs the Mod Tools' converter (bin\\converter.exe -nopause), the same step as Asset Manager's Convert
  4. compiles the map's BSP with bin\\cod2map.exe into raw\\maps\\tz_syntax_test.d3dbsp (no lights: the
     syntax test doesn't need them)
  5. writes syntax_test_log.txt next to this script: what each step did and every error or warning line
  6. asks whether to start the game on the map, so you can look at the ramps

Send me syntax_test_log.txt. It holds only tool messages, no game data.
"""

import argparse
import datetime
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "tz_syntax_test"
FOLDERS = ("map_source", "texture_assets", "source_data", "model_export", "mods")
CANDIDATES = [
    r"C:\Program Files (x86)\Steam\steamapps\common\Call of Duty Black Ops",
    r"C:\Program Files\Steam\steamapps\common\Call of Duty Black Ops",
    r"D:\Steam\steamapps\common\Call of Duty Black Ops",
    r"D:\SteamLibrary\steamapps\common\Call of Duty Black Ops",
    r"E:\SteamLibrary\steamapps\common\Call of Duty Black Ops",
    r"F:\SteamLibrary\steamapps\common\Call of Duty Black Ops",
]
# Lines from the tools worth showing; everything else stays in the full log.
INTERESTING = re.compile(r"error|warning|leak|unknown|usage|couldn't|could not|can't|cannot|failed|missing|bad |"
                         r"patch|curve|mesh|" + NAME, re.I)

log_lines = []


def say(msg=""):
    print(msg)
    log_lines.append(msg)


def is_game_dir(d):
    return bool(d) and os.path.isdir(os.path.join(d, "bin")) and (
        os.path.isfile(os.path.join(d, "BlackOps.exe")) or os.path.isfile(os.path.join(d, "bin", "converter.exe")))


def find_game(arg):
    if arg:
        return arg.strip('"')
    for d in CANDIDATES:
        if is_game_dir(d):
            return d
    print("I couldn't find your Black Ops folder (the one with BlackOps.exe and the Mod Tools' bin folder).")
    return input("Paste its full path here and press Enter: ").strip().strip('"')


def run_tool(label, cmd, cwd, timeout=3600):
    """Runs one tool, keeps its whole output in the log, prints only the lines worth reading."""
    say(f"\n== {label}")
    say("   command: " + " ".join(f'"{c}"' if " " in c else c for c in cmd))
    try:
        p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout,
                           stdin=subprocess.DEVNULL)
        out = p.stdout.decode("utf-8", "replace")
        code = p.returncode
    except FileNotFoundError:
        say("   not found: " + cmd[0])
        return None, ""
    except subprocess.TimeoutExpired:
        say(f"   still running after {timeout // 60} minutes, so I stopped waiting for it")
        return None, ""
    except OSError as e:
        say(f"   couldn't start it: {e}")
        return None, ""
    shown = [l.rstrip() for l in out.splitlines() if INTERESTING.search(l)]
    say(f"   exit code {code}, {len(out.splitlines())} lines of output")
    for l in shown[:60]:
        say("   | " + l)
    if len(shown) > 60:
        say(f"   | ... and {len(shown) - 60} more such lines (all in the full output below)")
    return code, out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", help="the Black Ops folder (found by itself on the usual Steam paths)")
    ap.add_argument("--no-convert", action="store_true", help="skip the converter step")
    ap.add_argument("--no-compile", action="store_true", help="skip the BSP compile")
    ap.add_argument("--no-start", action="store_true", help="don't offer to start the game")
    a = ap.parse_args()

    say(f"Syntax test run, {datetime.datetime.now():%Y-%m-%d %H:%M}")
    full_outputs = []
    results = {}

    # 1. the test map
    out = os.path.join(HERE, "syntax_out")
    if os.path.isdir(out):
        shutil.rmtree(out)
    say("\n== Writing the test map")
    p = subprocess.run([sys.executable, os.path.join(HERE, "syntax_test.py"), out],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    for l in p.stdout.decode("utf-8", "replace").splitlines():
        say("   | " + l)
    if p.returncode != 0 or not os.path.isfile(os.path.join(out, "map_source", NAME + ".map")):
        say("   The test map wasn't written. Send me this log.")
        return finish(results, full_outputs, 1)
    results["write"] = "ok"

    # 2. copy into the game
    game = find_game(a.game)
    say(f"\n== Black Ops folder: {game}")
    if not is_game_dir(game):
        say("   That folder has no bin folder with the Mod Tools (bin\\converter.exe), or no BlackOps.exe.")
        say("   Install the Mod Tools into the game folder first (README step 0), then run me again.")
        return finish(results, full_outputs, 1)
    bin_dir = os.path.join(game, "bin")
    tools = {t: os.path.isfile(os.path.join(bin_dir, t)) for t in ("converter.exe", "cod2map.exe", "cod2rad.exe",
                                                                       "linker_pc.exe")}
    say("   Mod Tools found: " + ", ".join(f"{t} {'yes' if ok else 'NO'}" for t, ok in tools.items()))
    copied = 0
    for f in FOLDERS:
        src = os.path.join(out, f)
        if not os.path.isdir(src):
            continue
        for root, _, files in os.walk(src):
            rel = os.path.relpath(root, out)
            os.makedirs(os.path.join(game, rel), exist_ok=True)
            for fn in files:
                shutil.copy2(os.path.join(root, fn), os.path.join(game, rel, fn))
                copied += 1
    say(f"   copied {copied} files into the Black Ops folder")
    results["copy"] = "ok"

    # 3. converter (Asset Manager's Convert)
    if a.no_convert:
        results["convert"] = "skipped"
    elif not tools["converter.exe"]:
        results["convert"] = "converter.exe missing"
    else:
        code, text = run_tool("Converting the materials and the box model (converter.exe)",
                              [os.path.join(bin_dir, "converter.exe"), "-nopause"], bin_dir)
        full_outputs.append(("converter", text))
        bad = code is None or code != 0 or re.search(r"^\s*error", text, re.I | re.M)
        results["convert"] = "ok" if not bad else "had problems (see above)"
        if not bad:
            say("   ok")

    # 4. BSP compile
    if a.no_compile:
        results["compile"] = "skipped"
    elif not tools["cod2map.exe"]:
        results["compile"] = "cod2map.exe missing"
    else:
        raw_maps = os.path.join(game, "raw", "maps")
        os.makedirs(raw_maps, exist_ok=True)
        bsp = os.path.join(raw_maps, NAME + ".d3dbsp")
        if os.path.isfile(bsp):
            os.remove(bsp)
        src = os.path.join(game, "map_source", NAME + ".map")
        cmd = [os.path.join(bin_dir, "cod2map.exe"), "-platform", "pc", "-loadFrom", src, bsp]
        code, text = run_tool("Compiling the BSP (cod2map.exe)", cmd, bin_dir)
        full_outputs.append(("cod2map", text))
        if code is not None and re.search(r"unknown argument|usage:", text, re.I):
            # The command line the later games use was refused: try the plainer form once.
            code, text = run_tool("Compiling the BSP again, plainer command line (cod2map.exe)",
                                  [os.path.join(bin_dir, "cod2map.exe"), "-loadFrom", src, bsp], bin_dir)
            full_outputs.append(("cod2map, second try", text))
        if os.path.isfile(bsp) and code == 0:
            results["compile"] = f"ok ({os.path.getsize(bsp) // 1024} KB)"
            say("   ok, wrote raw\\maps\\" + NAME + ".d3dbsp")
        else:
            results["compile"] = "failed (see above)"
            if re.search(r"leak", text, re.I):
                say("   The compiler found a leak: the sealing box has a gap. Send me this log.")

    finish(results, full_outputs, 0)

    # 6. start the game
    if not a.no_start and results.get("compile", "").startswith("ok") and os.path.isfile(os.path.join(game,
                                                                                                    "BlackOps.exe")):
        ans = input("\nStart Black Ops on the test map now, to look at the ramps? (y/n): ").strip().lower()
        if ans.startswith("y"):
            subprocess.Popen([os.path.join(game, "BlackOps.exe"), "+set", "developer", "1",
                              "+devmap", NAME], cwd=game)
            print("Started. If the game says it can't find the map, build it in the Mod Tools Launcher instead:")
            print(f"pick {NAME}, tick Build Fastfile, press Build, then Run Map.")
    return 0


def finish(results, full_outputs, code):
    say("\n== Summary")
    for step in ("write", "copy", "convert", "compile"):
        if step in results:
            say(f"   {step:8} {results[step]}")
    say("\nWhat to look at in the game is in syntax_out\\" + NAME + "_notes.txt.")
    say("Send me syntax_test_log.txt (next to this script).")
    path = os.path.join(HERE, "syntax_test_log.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(log_lines) + "\n")
        for label, text in full_outputs:
            f.write(f"\n\n======== full output: {label} ========\n{text}")
    print(f"\nLog written to {path}")
    return code


if __name__ == "__main__":
    sys.exit(main() or 0)
