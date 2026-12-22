# Open work

Follow [XSH qualification](docs/roadmap.md#xsh-qualification) and the [first development runs](lab/evidence/refresh/2026-12-22-xsh.md). Preserve the daily pins.

- **Containment** — The [live Buildlib fixture](lab/evidence/refresh/2026-12-22-guest.md) passed scoped inference, coordinated cancellation and offline replay. Keep FX off the host. Reuse fleet tooling for a repeatable guest and fixed inference client before broader trials.
- **XSH** — Use the [matched track](lab/evidence/refresh/2026-12-22-transfer.md). Test the path and mkdir hints separately on fresh CLI ports. Cover process timeout and cleanup next. Keep held-out tasks sealed.
- **Inference** — Glimmer INT4 and its assistant are verified on disk. Defer live Splash trials behind the ports. Keep affine8 and Glimmer A8 experimental.

- **MX-02 — clean isolated rerun when the host is quiet:** full 6-task matrix and 128K-class ladder are recorded in [lab/evidence/refresh/2026-12-16.md](lab/evidence/refresh/2026-12-16.md), but other host work and pre-existing swap remained active; rerun on a quiescent host if absolute timing is needed. Operational guidance from the measured pressure-2/swap growth: run contexts near 128K one lane at a time on 48 GB; keep the shipped two-child cap for ordinary coding.
- **Hardware — AC power:** confirm the host adapter can hold charge under sustained GPU+CPU load before unattended multi-hour runs.
- **Optional — decision-model spike:** DM-01..DM-05 remain deferred behind the new-host rebaseline; Clef-Flash oQ4e speed was already rejected on the previous host.
- **Upstream oMLX watch:** [jundot/omlx#6271](https://github.com/jundot/omlx/discussions/6271) remains relevant given slow overlapping decode. R8-02 verified affine8 packing and restore. Require independent coding checks before adoption.
- **Upstream FX watch:** track upstream fx releases and keep the `laputa-systems/fx` fork delta small; verify the three-route provider specialization plan in `docs/roadmap.md`.
- **FX local-only enforcement** — Candidate `4b5ab46d8` passed the offline conflict probe. Verify interactive, ACP, saved-session and child paths in containment before considering adoption. Keep trusted settings on d09ab5f8.
- **Upstream Oxil watch:** Revisit on improved batched speculative decoding or prefix reuse. [R8-08](lab/evidence/refresh/2026-12-22.md#r8-08-oxil) confirmed batching but lost both pairs.
