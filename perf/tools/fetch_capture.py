#!/usr/bin/env python3
"""Pull a BENCH capture from the Vita over VitaShell's FTP server and analyse it.

On the Vita: VitaShell, press SELECT (FTP on; it shows ftp://<ip>:1337). Same private Wi-Fi as the PC.
On the PC:   python fetch_capture.py <vita-ip> [--model "PCH-1000"] [--firmware 3.65] [--note "..."]
Creates perf/captures/<date>_<time>/ with raw/ (bo1_perf.log, bo1_perf.prev.log, settings.txt, cmdline.txt),
metadata you typed, and the analysis (analyze_perf.py). Only the Python standard library.
"""
import argparse, datetime, ftplib, io, json, os, subprocess, sys

FILES = ['/ux0:/data/bo1zombies/bo1_perf.log', '/ux0:/data/bo1zombies/bo1_perf.prev.log',
         '/ux0:/data/bo1zombies/settings.txt', '/ux0:/app/BOZB00001/bench/cmdline.txt']
HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ip')
    ap.add_argument('--port', type=int, default=1337)
    ap.add_argument('--model', default='')
    ap.add_argument('--firmware', default='')
    ap.add_argument('--map', default='zombie_theater')
    ap.add_argument('--note', default='')
    ap.add_argument('--out', default=os.path.join(HERE, '..', 'captures'))
    a = ap.parse_args()
    d = os.path.join(a.out, datetime.datetime.now().strftime('%Y-%m-%d_%H%M'))
    os.makedirs(os.path.join(d, 'raw'))
    ftp = ftplib.FTP()
    ftp.connect(a.ip, a.port, timeout=20)
    ftp.login()
    got = []
    for path in FILES:
        b = io.BytesIO()
        try:
            ftp.retrbinary('RETR ' + path, b.write)
        except ftplib.all_errors as e:
            print('not fetched: %s (%s)' % (path, e))
            continue
        open(os.path.join(d, 'raw', os.path.basename(path)), 'wb').write(b.getvalue())
        got.append(path)
        print('fetched %s (%d bytes)' % (path, len(b.getvalue())))
    ftp.quit()
    json.dump({'vita_model': a.model, 'firmware': a.firmware, 'map': a.map, 'note': a.note, 'fetched': got,
               'fetched_at': datetime.datetime.now().isoformat()}, open(os.path.join(d, 'workload.json'), 'w'), indent=1)
    logs = [os.path.join(d, 'raw', 'bo1_perf.log')]
    subprocess.call([sys.executable, os.path.join(HERE, 'analyze_perf.py')] + logs + ['--out', os.path.join(d, 'analysis')])
    print('capture in', d)


if __name__ == '__main__':
    main()
