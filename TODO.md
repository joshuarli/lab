# Open work

Start at the [agent handoff](docs/roadmap.md#agent-handoff), then follow [XSH Autonomy](docs/roadmap.md#xsh-autonomy). Preserve the daily pins.

- **Containment** — Use the pinned Buildlib guest and fixed inference connection only. Keep FX evaluations off the host. Requalify changes to the route before live use. Keep [host memory stops](lab/README.md#manual-guest-queue) active for every model.
- **XSH** — Include [affected callers](lab/evidence/refresh/2026-12-22-integration.md) when changing types. Measure whether authors use the [new binding advice](lab/evidence/refresh/2026-12-22-binding.md) on fresh work. Test [typed parsing](lab/evidence/refresh/2026-12-22-telemetry.md) separately. Preserve the [matched pairs](lab/README.md#active-xsh-evaluation) and [offline queue report](lab/README.md#review-a-completed-queue). Keep development tickets separate from the sealed qualification split.
- **Fluency** — Follow the [XSH agent fluency](docs/roadmap.md#xsh-agent-fluency) items in order. Start with checker fixes and help for the [failures Glimmer actually makes](lab/evidence/refresh/2026-12-22-fluency.md).
- **Fleet** — Follow the [open proposals](docs/roadmap.md#take-over-the-open-changes) through review. Then take the [next small P3 ticket](docs/roadmap.md#pick-the-next-ticket) that nobody has claimed, in any tier. Track independently merged work separately.
- **Inference** — Keep [native Glimmer oQ4e](lab/evidence/refresh/2026-12-22-glimmer.md) daily. Use one low-effort [official INT4 lane](lab/evidence/refresh/2026-12-22-int4.md#guest-deliveries) for useful guest work. The [width comparison](lab/evidence/refresh/2026-12-22-lanes.md#completed-low-effort-runs) and [pressure stop](lab/evidence/refresh/2026-12-22-effort.md#delivery-result) do not justify a new default. Keep kernel and model exploration parked.
- **Hardware — AC power:** confirm the host adapter can hold charge under sustained GPU+CPU load before unattended multi-hour runs.
- **Optional — decision-model spike:** DM-01..DM-05 remain deferred behind the new-host rebaseline; Clef-Flash oQ4e speed was already rejected on the previous host.
- **Upstream oMLX watch:** [jundot/omlx#6271](https://github.com/jundot/omlx/discussions/6271) remains relevant given slow overlapping decode. Archive the Qwen4 affine8 result with its original model.
- **Upstream FX watch:** track upstream fx releases and keep the `laputa-systems/fx` fork delta small; verify the three-route provider specialization plan in `docs/roadmap.md`.
- **FX local-only enforcement** — Candidate `4b5ab46d8` passed the offline conflict probe. Verify interactive, ACP, saved-session and child paths in containment before considering adoption. Keep trusted settings on d09ab5f8.
- **Upstream Oxil watch:** Revisit on improved batched speculative decoding or prefix reuse. [R8-08](lab/evidence/refresh/2026-12-22.md#r8-08-oxil) confirmed batching but lost both pairs.
