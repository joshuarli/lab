# 2026-12-27: LAB198 indexed prefix-loop decision

The registered single-factor experiment after LAB190 is qualified: the
ordinary numeric prefix comparison retains byte/offset/bounds/refusal
semantics and uses a cached length and indexed loop rather than a range
iterator. No other compiler helper changes.

[Original prereg](../../../experiments/singularity/lab198-prefix-iterator/PREREG.md)
and [isolated receipts](../../../experiments/singularity/lab198-prefix-iterator/RESULTS.md)
record the exact post-LAB190 baseline, repeated A/B whole allocation,
the nonnested profile-group counts (unchanged), and direct independent
4,784-case oracle, historic 1,567/4,476/11, selected/fuel/refusals and
matched owned interruption. All three cohorts pass the preregistered
allocation/peak thresholds: WC10 −12.85916%, Count32 −14.95023%,
Schema35 −14.92448% requested bytes. No combined allocation claim.

[Separate composition](../../../experiments/singularity/lab198-prefix-iterator/COMPOSITION-RESULTS.md)
on LAB194 landed f840fb3a repeats 35 historical batches, 20 bounded
donor/feature/control arms, four type/fuel observations, six direct
prefix/Lexed observations and 14 checks, all exact accepted raw bytes.
The original default fuel caps and unsupported-family/range holds remain.
No CPU, wall latency, RSS, native or production claim.
