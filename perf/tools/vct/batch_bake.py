"""Batch light baker: drop converted zones (.ff) on bake_drop.bat (or pass them here) and every map is baked and
patched in one go. The original zones are never changed; patched copies go to a "baked" folder next to each zone.

Usage: batch_bake.py [--settings bake_settings.ini] [--dry-run] <zone.ff | folder | scene.bin | vitalight .bin> ...

For each zone <map>.ff:
  1. world_dump.py + zone_dump.py  -> work/<map>/world.pkl, zone.pkl  (kept and reused while the .ff is unchanged)
  2. prep_scene.py with the map's vitalight mask (main/vitalight/<map>.bin) -> work/<map>/scene.bin
  3. pt_bake (or vct_bake) -> <map>_<baker>.bin
  4. patch_zone.py -> baked/<map>.ff (+ before/after lightmap pictures)

The vitalight mask is looked for in: .bin files dropped together with the zones, the mask_folder setting, the zone's
own folder (and a vitalight folder in it), and main/vitalight/ in any parent folder (so a copy of the Vita data
folder, data/zone/Common/<map>.ff + data/main/vitalight/<map>.bin, works as it is).
A dropped scene.bin (from prep_scene.py or make_test_scene.py) is baked directly, with no zone to patch.
A folder is searched (not recursively) for .ff and .bin files.

Settings come from bake_settings.ini next to this script; it is written with defaults and comments on the first run.
Bake binaries: pt_bake.exe / vct_bake.exe (Windows) or pt_bake / vct_bake next to this script; if missing they are
built from pt_bake.c / vct_bake.c with gcc (or cc) when one is on PATH."""
import configparser, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.environ.get('BATCH_BAKE_TOOLS', HERE)            # where the stage scripts live (overridable for tests)
WORLD_DUMP = os.environ.get('BATCH_BAKE_WORLD_DUMP', os.path.join(TOOLS, '..', 'lighting', 'world_dump.py'))
WIN = os.name == 'nt'

DEFAULT_SETTINGS = """\
; Settings for batch_bake.py / bake_drop.bat. Lines starting with ; are comments.

[bake]
; pt = Monte Carlo path tracer (pt_bake), vct = voxel cone tracer (vct_bake)
baker = pt
; path tracer: rays per lightmap texel. 256 or more for a final bake, 16-64 for a quick look.
samples = 256
; path tracer: light bounces (1 = what VCT bakes)
bounces = 1
; path tracer: let easy texels stop early. 0 = off; otherwise the fewest rays a texel gets (try 32).
adaptive_min_samples = 0
; path tracer: with adaptive on, a texel stops when its noise is below this fraction of its brightness
adaptive_tolerance = 0.03
; surface reflectance used for bounce light (both bakers)
albedo = 0.4
; longest ray / cone, in world units (both bakers)
maxdist = 1500
; how far AO looks for occluders, in world units (both bakers)
aorange = 160
; VCT only: voxel size in world units
voxel = 20
; CPU threads, 0 = all
threads = 0

[flags]
; Passed to the baker as environment variables. These are the calibrated candidate flags from perf/VCT_FIXES.md.
; The path tracer reads VCT_SPOT, VCT_SPOTCUT and VCT_TYPE_SCALE (they set the direct light D); the rest are VCT's.
VCT_SPOT = 1
VCT_TYPE_SCALE = 0.078,0.25,0.15
VCT_SINGLE = 1
VCT_DIROPAC = 1
VCT_INJFRONT = 1
VCT_AOSELF = 1
VCT_LODBIAS = -1
VCT_AONOFF = 0.5
VCT_AOT0 = 0.25
VCT_AOGAMMA = 2

[patch]
; how much of the baked direct light D to add to the lightmaps
scale_d = 1
; how much bounce light B to add. auto = 1 for the path tracer, 1.75 for VCT (its calibration).
scale_b = auto
; AO strength, 0 = off
ao = 0.6
; write before/after pictures of each lightmap page (needs Pillow)
pictures = yes

[paths]
; where patched zones go. Empty = a "baked" folder next to each zone.
output =
; extra folder to look for vitalight masks (<map>.bin)
mask_folder =
; where the intermediate files go (dumps, scene.bin, bake). Empty = a "work" folder inside the output folder.
work =
"""


class Log:
    def __init__(self): self.lines = []; self.f = None
    def __call__(self, *a):
        s = ' '.join(str(x) for x in a); print(s, flush=True); self.lines.append(s)
        if self.f: self.f.write(s + '\n'); self.f.flush()
    def open(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True); self.f = open(path, 'w', encoding='utf-8')
        for s in self.lines: self.f.write(s + '\n')


log = Log()


def magic(path):
    try:
        with open(path, 'rb') as f: return f.read(5)
    except OSError: return b''


def load_settings(path):
    if not os.path.exists(path):
        with open(path, 'w', encoding='utf-8') as f: f.write(DEFAULT_SETTINGS)
        log('wrote default settings to', path)
    cp = configparser.ConfigParser(inline_comment_prefixes=(';',)); cp.optionxform = str
    cp.read_string(DEFAULT_SETTINGS); cp.read(path, encoding='utf-8')
    return cp


def find_or_build(name, dry):
    exe = name + ('.exe' if WIN else '')
    cand = os.path.join(HERE, exe)
    if os.path.isfile(cand) and (WIN or os.access(cand, os.X_OK)): return cand
    src = os.path.join(HERE, name + '.c'); out = os.path.join(HERE, exe)
    cc = shutil.which('gcc') or shutil.which('cc')
    if not cc:
        raise SystemExit('%s not found next to this script, and no gcc on PATH to build it.\n'
                         'Put %s next to batch_bake.py, or install a gcc with OpenMP (MSYS2/MinGW on Windows).' % (exe, exe))
    cmd = [cc, '-O3', '-march=native', '-fopenmp', '-o', out, src, '-lm']
    log('building', exe, ':', ' '.join(cmd))
    if not dry:
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode: raise SystemExit('build failed:\n' + r.stderr[-3000:])
    return out


def mask_for(mp, ff, dropped_masks, mask_folder):
    cands = [dropped_masks.get(mp.lower())]
    if mask_folder: cands.append(os.path.join(mask_folder, mp + '.bin'))
    d = os.path.dirname(os.path.abspath(ff))
    cands += [os.path.join(d, mp + '.bin'), os.path.join(d, 'vitalight', mp + '.bin')]
    p = d
    for _ in range(6):
        cands.append(os.path.join(p, 'main', 'vitalight', mp + '.bin'))
        np_ = os.path.dirname(p)
        if np_ == p: break
        p = np_
    for c in cands:
        if c and os.path.isfile(c) and magic(c) == b'BO1LP': return c
    return None


def run(cmd, env, dry, what):
    shown = ' '.join('"%s"' % c if ' ' in c else c for c in cmd)
    log('   $', shown)
    if dry: return 0.0
    t0 = time.time()
    p = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    tail = []
    for line in p.stdout:
        line = line.rstrip()
        if line:
            tail = (tail + [line])[-40:]
            if any(k in line for k in ('gather', 'bake time', 'wrote', 'error', 'Error', 'page')): log('     ', line)
    if p.wait():
        log('     ' + '\n      '.join(tail[-15:]))
        raise RuntimeError('%s failed (exit %d)' % (what, p.returncode))
    return time.time() - t0


def fresh(out, *inputs):
    return os.path.isfile(out) and all(os.path.getmtime(out) >= os.path.getmtime(i) for i in inputs)


def main():
    args = sys.argv[1:]
    dry = '--dry-run' in args; args = [a for a in args if a != '--dry-run']
    sp = os.path.join(HERE, 'bake_settings.ini')
    if '--settings' in args:
        i = args.index('--settings'); sp = args[i + 1]; del args[i:i + 2]
    cfg = load_settings(sp)
    if not args:
        print(__doc__); return 1

    # ---- sort what was dropped
    zones, scenes, masks, skipped = [], [], {}, []
    def take(p):
        m = magic(p)
        if p.lower().endswith('.ff'): zones.append(p)
        elif m[:4] == b'VCT1': scenes.append(p)
        elif m == b'BO1LP': masks[os.path.splitext(os.path.basename(p))[0].lower()] = p
        else: skipped.append(p)
    for a in args:
        a = os.path.abspath(a.strip('"'))
        if os.path.isdir(a):
            for n in sorted(os.listdir(a)):
                q = os.path.join(a, n)
                if os.path.isfile(q) and (n.lower().endswith('.ff') or n.lower().endswith('.bin')): take(q)
        elif os.path.isfile(a): take(a)
        else: skipped.append(a)
    for s in skipped: log('skipping (not a zone, scene.bin or vitalight mask):', s)
    if not zones and not scenes:
        log('nothing to bake.'); return 1

    b = cfg['bake']; fl = cfg['flags']; pa = cfg['patch']; ph = cfg['paths']
    baker = b.get('baker', 'pt').strip().lower()
    if baker not in ('pt', 'vct'): raise SystemExit('baker must be pt or vct, not %r' % baker)
    sb = pa.get('scale_b', 'auto').strip().lower()
    sb = ('1' if baker == 'pt' else '1.75') if sb == 'auto' else sb
    sd, ao = pa.get('scale_d', '1').strip(), pa.get('ao', '0').strip()
    pics = pa.getboolean('pictures', True)
    if pics:
        try: import PIL  # noqa: F401
        except ImportError: pics = False; log('Pillow is not installed, so no lightmap pictures (pip install pillow).')
    if zones:
        try: import numpy  # noqa: F401
        except ImportError: raise SystemExit('numpy is needed for the zone tools: pip install numpy')

    env = dict(os.environ)
    for k, v in fl.items():
        if v.strip(): env[k] = v.strip()
    if baker == 'pt':
        env['PT_SPP'] = b.get('samples', '256').strip(); env['PT_BOUNCES'] = b.get('bounces', '1').strip()
        if b.getint('adaptive_min_samples', 0) > 0:
            env['PT_MINSPP'] = b.get('adaptive_min_samples').strip(); env['PT_TOL'] = b.get('adaptive_tolerance', '0.03').strip()
    if b.getint('threads', 0) > 0: env['OMP_NUM_THREADS'] = b.get('threads').strip()
    alb, maxd, aor = b.get('albedo', '0.4').strip(), b.get('maxdist', '1500').strip(), b.get('aorange', '160').strip()
    exe = find_or_build('pt_bake' if baker == 'pt' else 'vct_bake', dry)
    bake_args = [alb, maxd, aor] if baker == 'pt' else [b.get('voxel', '20').strip(), alb, maxd, aor]
    py = sys.executable

    stamp = time.strftime('%Y%m%d-%H%M%S')
    log('baker %s  %s  | scale_d %s scale_b %s ao %s | %d zone(s), %d scene(s)' % (
        baker, ('%s rays, %s bounce(s)' % (env['PT_SPP'], env['PT_BOUNCES'])) if baker == 'pt' else 'voxel ' + bake_args[0],
        sd, sb, ao, len(zones), len(scenes)))

    results = []
    for ff in zones:
        mp = os.path.splitext(os.path.basename(ff))[0]
        outdir = ph.get('output', '').strip() or os.path.join(os.path.dirname(ff), 'baked')
        work = os.path.join(ph.get('work', '').strip() or os.path.join(outdir, 'work'), mp)
        if log.f is None: log.open(os.path.join(outdir, 'bake_log_%s.txt' % stamp))
        log('\n== %s' % mp)
        t0 = time.time()
        try:
            mask = mask_for(mp, ff, masks, ph.get('mask_folder', '').strip())
            if not mask: raise RuntimeError('no vitalight mask %s.bin found (drop it together with the zone, or set mask_folder)' % mp)
            log('   mask', mask)
            out_ff = os.path.join(outdir, mp + '.ff')
            if os.path.abspath(out_ff) == os.path.abspath(ff): raise RuntimeError('output would overwrite the original zone; change the output setting')
            os.makedirs(work, exist_ok=True); os.makedirs(outdir, exist_ok=True)
            wp, zp, sc = (os.path.join(work, n) for n in ('world.pkl', 'zone.pkl', 'scene.bin'))
            if fresh(wp, ff) and not dry: log('   world dump up to date')
            else: run([py, WORLD_DUMP, ff, wp], env, dry, 'world_dump')
            if fresh(zp, ff) and not dry: log('   zone dump up to date')
            else: run([py, os.path.join(TOOLS, 'zone_dump.py'), ff, zp], env, dry, 'zone_dump')
            if fresh(sc, wp, zp, mask) and not dry: log('   scene up to date')
            else: run([py, os.path.join(TOOLS, 'prep_scene.py'), wp, zp, mask, sc], env, dry, 'prep_scene')
            ob = os.path.join(work, '%s_%s.bin' % (mp, baker))
            tb = run([exe, sc, ob] + bake_args, env, dry, baker + '_bake')
            cmd = [py, os.path.join(TOOLS, 'patch_zone.py'), ff, zp, ob, out_ff, sd, sb]
            if float(ao) > 0: cmd += ['--ao', ao]
            if pics: cmd += ['--png', os.path.join(outdir, mp + '_lightmap')]
            run(cmd, env, dry, 'patch_zone')
            if not dry and os.path.getsize(out_ff) != os.path.getsize(ff):
                raise RuntimeError('patched zone size differs from the original (%d vs %d bytes)' % (os.path.getsize(out_ff), os.path.getsize(ff)))
            results.append((mp, 'ok', time.time() - t0, tb, out_ff))
        except Exception as e:
            log('   FAILED:', e); results.append((mp, 'failed: %s' % e, time.time() - t0, 0, ''))

    for sc in scenes:
        nm = os.path.splitext(os.path.basename(sc))[0]
        outdir = ph.get('output', '').strip() or os.path.join(os.path.dirname(sc), 'baked')
        if log.f is None: log.open(os.path.join(outdir, 'bake_log_%s.txt' % stamp))
        log('\n== %s (scene.bin, no zone to patch)' % nm)
        t0 = time.time()
        try:
            os.makedirs(outdir, exist_ok=True)
            ob = os.path.join(outdir, '%s_%s.bin' % (nm, baker))
            tb = run([exe, sc, ob] + bake_args, env, dry, baker + '_bake')
            results.append((nm, 'ok', time.time() - t0, tb, ob))
        except Exception as e:
            log('   FAILED:', e); results.append((nm, 'failed: %s' % e, time.time() - t0, 0, ''))

    log('\n== summary')
    for mp, st, tt, tb, out in results:
        log('   %-24s %-8s %7.1f s  %s' % (mp, st if st == 'ok' else 'FAILED', tt, out if st == 'ok' else st[8:]))
    if any(st == 'ok' and out.endswith('.ff') for _, st, _, _, out in results):
        log('\nTo try a map on the Vita: back up ux0:data/bo1zombies/zone/Common/<map>.ff, copy the baked one over it,')
        log('and if you have used HD MODE on that map, delete ux0:data/bo1zombies/main/vitalight/<map>.baked so it rebakes.')
    if log.f: log('log:', log.f.name)
    return 0 if all(st == 'ok' for _, st, _, _, _ in results) else 2


if __name__ == '__main__':
    sys.exit(main())
