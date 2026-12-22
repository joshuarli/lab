# Open work

Follow [XSH Autonomy](docs/roadmap.md#xsh-autonomy) and the [development queue](lab/evidence/refresh/2026-12-22-autonomy.md). Preserve the daily pins.

- **Containment** — Use the pinned Buildlib guest and fixed inference connection only. Keep FX evaluations off the host. Requalify changes to the route before live use.
- **XSH** — Include [affected callers](lab/evidence/refresh/2026-12-22-integration.md) when changing types. Compare the [optional nested Result advice](lab/evidence/refresh/2026-12-22-guidance.md) and [typed parsing](lab/evidence/refresh/2026-12-22-telemetry.md) separately on fresh work. Preserve the [matched pairs](lab/README.md#active-xsh-evaluation) and [offline queue report](lab/README.md#review-a-completed-queue). All 22 development tickets including the [complete module](lab/evidence/refresh/2026-12-22-integration.md#editing-a-complete-module) remain separate from the sealed qualification split.
- **Fleet** — Take the [live Buildlib test](lab/evidence/refresh/2026-12-22-fleet-tests.md) through whole-module checks and human review. [XSH #1029](https://github.com/laputa-systems/xsh/pull/1029) is a tooling proposal. Historical solutions already upstream earn no new merges.
- **Inference** — [Official Glimmer INT4 and DFlash2](lab/evidence/refresh/2026-12-22-int4.md#guest-cancellation) passed tool use and guest cancellation. Compare real submissions on the same contracts before choosing a daily replacement. Require observed INT8 projection prefill before crediting M5 acceleration. Keep affine8 and Glimmer A8 experimental.

- **MX-02 — clean isolated rerun when the host is quiet:** full 6-task matrix and 128K-class ladder are recorded in [lab/evidence/refresh/2026-12-16.md](lab/evidence/refresh/2026-12-16.md), but other host work and pre-existing swap remained active; rerun on a quiescent host if absolute timing is needed. Operational guidance from the measured pressure-2/swap growth: run contexts near 128K one lane at a time on 48 GB; keep the shipped two-child cap for ordinary coding.
- **Hardware — AC power:** confirm the host adapter can hold charge under sustained GPU+CPU load before unattended multi-hour runs.
- **Optional — decision-model spike:** DM-01..DM-05 remain deferred behind the new-host rebaseline; Clef-Flash oQ4e speed was already rejected on the previous host.
- **Upstream oMLX watch:** [jundot/omlx#6271](https://github.com/jundot/omlx/discussions/6271) remains relevant given slow overlapping decode. R8-02 verified affine8 packing and restore. Require independent coding checks before adoption.
- **Upstream FX watch:** track upstream fx releases and keep the `laputa-systems/fx` fork delta small; verify the three-route provider specialization plan in `docs/roadmap.md`.
- **FX local-only enforcement** — Candidate `4b5ab46d8` passed the offline conflict probe. Verify interactive, ACP, saved-session and child paths in containment before considering adoption. Keep trusted settings on d09ab5f8.
- **Upstream Oxil watch:** Revisit on improved batched speculative decoding or prefix reuse. [R8-08](lab/evidence/refresh/2026-12-22.md#r8-08-oxil) confirmed batching but lost both pairs.
