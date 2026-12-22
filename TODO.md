# Open work

The previous M1 Max/Pi stack's Campaign 2 follow-ups and Oxil spike are complete and historical (see [README.md](README.md)). R8-01 shipped oMLX 0.8.8. Next is R8-02 (affine8 KV) in [docs/roadmap.md](docs/roadmap.md#status), on the `sentry` M5 Max host. Other open items:

- **MX-02 — clean isolated rerun when the host is quiet:** full 6-task matrix and 128K-class ladder are recorded in [lab/evidence/refresh/2026-12-16.md](lab/evidence/refresh/2026-12-16.md), but other host work and pre-existing swap remained active; rerun on a quiescent host if absolute timing is needed. Operational guidance from the measured pressure-2/swap growth: run contexts near 128K one lane at a time on 48 GB; keep the shipped two-child cap for ordinary coding.
- **Hardware — AC power:** confirm the host adapter can hold charge under sustained GPU+CPU load before unattended multi-hour runs.
- **Optional — decision-model spike:** DM-01..DM-05 remain deferred behind the new-host rebaseline; Clef-Flash oQ4e speed was already rejected on the previous host.
- **Upstream oMLX watch:** [jundot/omlx#6271](https://github.com/jundot/omlx/discussions/6271) (concurrent/chunked prefill scheduling) is still the main serving bottleneck to watch. QSA KV quantization merged in [#6015](https://github.com/jundot/omlx/pull/6015); R8-02 tests it.
- **Upstream FX watch:** track upstream fx releases and keep the `laputa-systems/fx` fork delta small; verify the three-route provider specialization plan in `docs/roadmap.md`.
- **FX local-only enforcement:** the shipped upstream-profile FX still compiles built-in providers and accepts CLI provider overrides; only the qwen4 config and launcher pin `omlx`. The fork's fleet profile now admits the loopback `omlx` route. Qualifying that artifact, and proving no path reaches a non-local provider, is R8-03. Do not duplicate the admission logic here.
- **Upstream Oxil watch:** v0.2.x advertises continuous batching and PLE offload, which meets the revisit condition. R8-08 covers it.
