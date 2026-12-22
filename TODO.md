# Open work

Follow [XSH Autonomy](docs/roadmap.md#xsh-autonomy) and the [development queue](lab/evidence/refresh/2026-12-22-autonomy.md). Preserve the daily pins.

- **Containment** — Use the pinned Buildlib guest and fixed inference connection only. Keep FX evaluations off the host. Requalify changes to the route before live use.
- **XSH** — Include [affected callers](lab/evidence/refresh/2026-12-22-integration.md) when changing types. Test whether the [optional nested Result advice](lab/evidence/refresh/2026-12-22-guidance.md) can cover the [missed immutable binding](lab/evidence/refresh/2026-12-22-log-files.md). Test [typed parsing](lab/evidence/refresh/2026-12-22-telemetry.md) separately. Preserve the [matched pairs](lab/README.md#active-xsh-evaluation) and [offline queue report](lab/README.md#review-a-completed-queue). Keep all 24 development tickets separate from the sealed qualification split.
- **Fleet** — Track [Buildlib #142](https://github.com/laputa-systems/buildlib/pull/142) and [XSH #1029](https://github.com/laputa-systems/xsh/pull/1029) through review. The [Buildlib proposal](lab/evidence/refresh/2026-12-22-fleet-tests.md#proposal) passed caller tests and the mutation judge. Historical solutions already upstream earn no new merges.
- **Inference** — [Glimmer oQ4e](lab/evidence/refresh/2026-12-22-glimmer.md) is the daily model. Compare native decoding without speculation and [official INT4 with DFlash2](lab/evidence/refresh/2026-12-22-int4.md#guest-deliveries) in disposable guests. Retry native DFlash2 only with memory headroom. Qualify mixed-context scheduling and pressure before longer queues. Require observed INT8 projections before crediting M5 acceleration.
- **Hardware — AC power:** confirm the host adapter can hold charge under sustained GPU+CPU load before unattended multi-hour runs.
- **Optional — decision-model spike:** DM-01..DM-05 remain deferred behind the new-host rebaseline; Clef-Flash oQ4e speed was already rejected on the previous host.
- **Upstream oMLX watch:** [jundot/omlx#6271](https://github.com/jundot/omlx/discussions/6271) remains relevant given slow overlapping decode. Archive the Qwen4 affine8 result with its original model.
- **Upstream FX watch:** track upstream fx releases and keep the `laputa-systems/fx` fork delta small; verify the three-route provider specialization plan in `docs/roadmap.md`.
- **FX local-only enforcement** — Candidate `4b5ab46d8` passed the offline conflict probe. Verify interactive, ACP, saved-session and child paths in containment before considering adoption. Keep trusted settings on d09ab5f8.
- **Upstream Oxil watch:** Revisit on improved batched speculative decoding or prefix reuse. [R8-08](lab/evidence/refresh/2026-12-22.md#r8-08-oxil) confirmed batching but lost both pairs.
