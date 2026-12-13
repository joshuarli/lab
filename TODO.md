# Open work

- **Decomposed delegation experiment:** retry the two failed `shck` Rust tasks (`shck-1-transitive-cache`, `shck-2-minified-heredoc` in [lab/coding/shck-tasks.json](lab/coding/shck-tasks.json)) using the decomposed Pi workflow (`scout` low → `worker` high → `mechanic` low → `scout` low → deterministic verification) at matched total compute/time budgets against the single-worker 128K `high` runs.
- **Unattended AC power budget:** resolve the AC battery drain observed under 4+ hours of continuous full GPU + concurrent CPU builds (93% → 6%) before running multi-hour unattended jobs.
- **Upstream oMLX watch:** prioritize [jundot/omlx#6271](https://github.com/jundot/omlx/discussions/6271) (concurrent/chunked prefill scheduling, now the primary serving bottleneck) ahead of [jundot/omlx#5986](https://github.com/jundot/omlx/issues/5986) (QSA KV quantization).
- **Serving probe follow-up (when next re-running probes):** verify active mid-inference cancellation (the Campaign 2 probe finished before cancellation fired) and continuously sample peak footprint during long-context prefill/decode.
