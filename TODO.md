# Open work

The previous M1 Max/Pi stack's Campaign 2 follow-ups and Oxil spike are complete and historical (see [README.md](README.md)). Current open items are on the Apple M5 Max host and FX native stack:

- **MX-02 — clean isolated rerun when the host is quiet:** full 6-task matrix and 128K-class ladder are recorded in [lab/evidence/refresh/2026-12-16.md](lab/evidence/refresh/2026-12-16.md), but other host work and pre-existing swap remained active; rerun on a quiescent host if absolute timing is needed. Operational guidance from the measured pressure-2/swap growth: run contexts near 128K one lane at a time on 48 GB; keep the shipped two-child cap for ordinary coding.
- **Hardware — AC power:** confirm the host adapter can hold charge under sustained GPU+CPU load before unattended multi-hour runs.
- **Optional — decision-model spike:** DM-01..DM-05 remain deferred behind the new-host rebaseline; Clef-Flash oQ4e speed was already rejected on the previous host.
- **Upstream oMLX watch:** prioritize [jundot/omlx#6271](https://github.com/jundot/omlx/discussions/6271) (concurrent/chunked prefill scheduling) ahead of [jundot/omlx#5986](https://github.com/jundot/omlx/issues/5986) (QSA KV quantization).
- **Upstream FX watch:** track upstream fx releases and keep the `laputa-systems/fx` fork delta small; verify the three-route provider specialization plan in `docs/roadmap.md`.
- **FX local-only enforcement — deferred to the F1 fleet profile:** qwen4 config/launcher pins `omlx` and uses no external credentials, but upstream-profile FX still compiles built-in providers and accepts CLI provider overrides. Do not duplicate that admission logic on FX `main`; the in-flight `laputa-systems/fx` F1 compile-time fleet profile owns disabled-route admission for all three consumer routes. Before adopting a fork fleet artifact, include qwen4's loopback `omlx` route and prove direct flags/config overrides/picker/login/sessions/children cannot reach non-local providers.
- **Upstream Oxil watch:** revisit [zach0028/oxil](https://github.com/zach0028/oxil) if continuous batching (or PLE offload) lands, or if single-lane >256K context sessions become a regular need.
