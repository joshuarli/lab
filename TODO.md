# Open work

The previous M1 Max/Pi stack's Campaign 2 follow-ups and Oxil spike are complete and historical (see [README.md](README.md)). Current open items are on the Apple M5 Max host and FX native stack:

- **MX-02 follow-up — clean isolated M5 Max rebaseline:** current serving probes and 3-task coding sample are provisional on a shared host; rerun the full 6-task matrix/long-context ladder on a quiet host, and check whether long 131K/two-lane sessions need lower concurrency after the observed pressure level 2 and swap growth on 48 GB.
- **Hardware — AC power:** confirm the host adapter can hold charge under sustained GPU+CPU load before unattended multi-hour runs.
- **Optional — decision-model spike:** DM-01..DM-05 remain deferred behind the new-host rebaseline; Clef-Flash oQ4e speed was already rejected on the previous host.
- **Upstream oMLX watch:** prioritize [jundot/omlx#6271](https://github.com/jundot/omlx/discussions/6271) (concurrent/chunked prefill scheduling) ahead of [jundot/omlx#5986](https://github.com/jundot/omlx/issues/5986) (QSA KV quantization).
- **Upstream FX watch:** track upstream fx releases and keep the `laputa-systems/fx` fork delta small; verify the three-route provider specialization plan in `docs/roadmap.md`.
- **FX local-only enforcement:** qwen4 config/launcher pins `omlx` and uses no external credentials, but upstream FX still compiles built-in providers and accepts CLI provider overrides; enforce local-only provider admission in the FX fork under the F5 specialization plan.
- **Upstream Oxil watch:** revisit [zach0028/oxil](https://github.com/zach0028/oxil) if continuous batching (or PLE offload) lands, or if single-lane >256K context sessions become a regular need.
