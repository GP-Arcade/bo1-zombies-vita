# Captures

One folder per hardware capture: `YYYY-MM-DD_HHMM[_label]/` (`perf/tools/fetch_capture.py` creates it).

```
raw/            bo1_perf.log (and .prev), settings.txt, the cmdline.txt used - unedited
workload.json   Vita model, firmware, map, preset, HD MODE, battery/charger, notes
analysis/       metadata.json, frameperf.csv, events/<TYPE>.jsonl, other_lines.txt, summary.md, summary.json
NOTES.md        conclusions for this capture
```

Each folder states which kind of evidence it is: **hardware capture**. Emulator runs and cloud self-tests never go
here.
