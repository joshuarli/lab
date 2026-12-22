# Open work

R8 awaits FX provider enforcement. See [roadmap status](docs/roadmap.md#status) and the [FX reference](lab/evidence/refresh/2026-12-22.md#r8-04-old-fx-arm).

- **Coding task isolation** — Both models wrote to fixed paths in system temp despite TMPDIR. Check write confinement for shell and file tools before broader trials. Preserve independent grading and retest Glimmer on fresh edits, including the [JSON environment case](lab/evidence/refresh/2026-12-22.md#glimmer-coding).

- **MX-02 — clean isolated rerun when the host is quiet:** full 6-task matrix and 128K-class ladder are recorded in [lab/evidence/refresh/2026-12-16.md](lab/evidence/refresh/2026-12-16.md), but other host work and pre-existing swap remained active; rerun on a quiescent host if absolute timing is needed. Operational guidance from the measured pressure-2/swap growth: run contexts near 128K one lane at a time on 48 GB; keep the shipped two-child cap for ordinary coding.
- **Hardware — AC power:** confirm the host adapter can hold charge under sustained GPU+CPU load before unattended multi-hour runs.
- **Optional — decision-model spike:** DM-01..DM-05 remain deferred behind the new-host rebaseline; Clef-Flash oQ4e speed was already rejected on the previous host.
- **Upstream oMLX watch:** [jundot/omlx#6271](https://github.com/jundot/omlx/discussions/6271) remains relevant given slow overlapping decode. R8-02 verified affine8 packing and restore. Require independent coding checks before adoption.
- **Upstream FX watch:** track upstream fx releases and keep the `laputa-systems/fx` fork delta small; verify the three-route provider specialization plan in `docs/roadmap.md`.
- **FX local-only enforcement:** R8-03 rejected fleet a76258a9. A configured remote route plus an explicit agent flag overrides FX_PROVIDER=omlx in the [network-denied probe](lab/evidence/refresh/2026-12-22.md#r8-03-offline-rejection). Require a per-consumer provider restriction in FX. Keep trusted settings on d09ab5f8. Match the R8-04 sample after the fix.
- **Upstream Oxil watch:** Revisit on improved batched speculative decoding or prefix reuse. [R8-08](lab/evidence/refresh/2026-12-22.md#r8-08-oxil) confirmed batching but lost both pairs.
