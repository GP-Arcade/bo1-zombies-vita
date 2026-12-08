# Optimization history

No optimizations yet. None will be made before a hardware baseline exists (PERFORMANCE_BASELINE.md).

Each entry will record: the hypothesis and the profiling evidence behind it; the change (dvar setting, `cmdline.txt`
option, GSC change, or eboot binary patch with its script); the build identifier; before and after captures (folder
names in `perf/captures/`, same scene, at least three runs each, or one `bo1_abtest` run); the measured difference
with its spread; visual and gameplay checks; and the decision (kept or reverted). Changes are kept only when the
measured benefit is clearly larger than the run-to-run spread, with no visual or gameplay regression. The release VPK
changes only after a kept change has been confirmed on hardware.

Candidate levers already in the engine (switchable, so they can be A/B tested without patching): the `r_vita_*`
renderer options and `bo1_mod_*` / `cg_mod_*` server and client options
(`perf/reference/dvars_sprint_circle_eboot.txt`). For example `r_vita_midflush`, `r_vita_halffx`/`halffoliage`,
`r_vita_fogcull`, `bo1_mod_ailod` (0 in release), `bo1_mod_svfast` (0 in release), `bo1_mod_scriptperf` (0 in
release). Their effects are unmeasured until the baseline exists.
