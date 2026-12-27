Prefix: LABS
Next: 1

# Open work

Start at the [agent handoff](docs/roadmap.md#agent-handoff), then follow [agent-first XSH](docs/roadmap.md#agent-first-xsh).

- **Research — xinfer (paused)** — Paused by Joshua on 2026-12-26 for lack of memory; do not start until Joshua resumes it. Then: [XINF-0 handoff](xinfer/README.md). Run `make xinfer-next` for independent offline fixture work. Review the [native CPU prototype](xinfer/README.md#native-cpu-gate) before XINF-1. Existing active commitments retain priority. File new research in the [research task format](docs/research/README.md).
- **Containment** — Any agent with tools runs only in the pinned Buildlib guest. Muse runs on the host only as a tool-less text author. Keep FX evaluations off the host. Requalify changes to the route before live use. Keep [host memory stops](lab/README.md#manual-guest-queue) active for every model.
- **XSH** — Include [affected callers](lab/evidence/refresh/2026-12-22-integration.md) when changing types. Measure whether authors use the [new binding advice](lab/evidence/refresh/2026-12-22-binding.md) on fresh work. Test [typed parsing](lab/evidence/refresh/2026-12-22-telemetry.md) separately. Preserve the [matched pairs](lab/README.md#active-xsh-evaluation) and [offline queue report](lab/README.md#review-a-completed-queue). Keep development tickets separate from the sealed qualification split.
- **Fluency** — Follow the [XSH agent fluency](docs/roadmap.md#xsh-agent-fluency) items in order. The [guide screen](lab/evidence/refresh/2026-12-22-guides.md) puts exact repair before guide text. Next is what repair cannot fix.
- **Language** — Explain the errors the [mistake corpus](lab/mistakes/README.md) still marks bare (E4), then decide the forms that exact repair cannot fix (E3) under the [language policy](docs/roadmap.md#language-policy).
- **Fleet** — Follow the [open proposals](docs/roadmap.md#take-over-the-open-changes) through review. Then take the [next small P3 ticket](docs/roadmap.md#pick-the-next-ticket) that nobody has claimed, in any tier. Track independently merged work separately.
- **Inference (parked)** — Allowed again since 2026-12-25, but behind the active work. [Neutrino-2](lab/evidence/refresh/2026-12-24-neutrino.md) was tried and not adopted; repeat its two role runs only for a version that sends valid FX shell calls. [What is kept](docs/roadmap.md#local-inference-parked) and how to restore it.
- **Hardware — AC power:** confirm the host adapter can hold charge under sustained GPU+CPU load before unattended multi-hour runs.
- **Optional — decision-model spike:** DM-01..DM-05 remain deferred behind the new-host rebaseline; Clef-Flash oQ4e speed was already rejected on the previous host.
- **Upstream oMLX watch:** [jundot/omlx#6271](https://github.com/jundot/omlx/discussions/6271) remains relevant given slow overlapping decode. Archive the Qwen4 affine8 result with its original model.
- **Upstream FX watch:** track upstream fx releases and keep the `laputa-systems/fx` fork delta small; verify the three-route provider specialization plan in `docs/roadmap.md`.
- **FX local-only enforcement** — Candidate `4b5ab46d8` passed the offline conflict probe. Verify interactive, ACP, saved-session and child paths in containment before considering adoption. Keep trusted settings on d09ab5f8.
- **Upstream Oxil watch:** Revisit on improved batched speculative decoding or prefix reuse. [R8-08](lab/evidence/refresh/2026-12-22.md#r8-08-oxil) confirmed batching but lost both pairs.
