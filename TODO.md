# Open work

All Campaign 2 follow-ups (active cancellation, 1 s continuous peak-memory sampling, decomposed delegation on `shck-1`/`shck-2`, AC power diagnosis, and the conservative Oxil spike) are complete; results are in [README.md](README.md). Remaining items are external hardware or upstream watches:

- **Hardware — AC charger:** switch from the 30W USB-C Power Adapter to a ≥96W/140W charger before running unattended multi-hour GPU+CPU jobs.
- **Upstream oMLX watch:** prioritize [jundot/omlx#6271](https://github.com/jundot/omlx/discussions/6271) (concurrent/chunked prefill scheduling, primary serving bottleneck) ahead of [jundot/omlx#5986](https://github.com/jundot/omlx/issues/5986) (QSA KV quantization).
- **Upstream Oxil watch:** revisit [zach0028/oxil](https://github.com/zach0028/oxil) if continuous batching (or PLE offload) lands, or if single-lane >256K context sessions become a regular need.
