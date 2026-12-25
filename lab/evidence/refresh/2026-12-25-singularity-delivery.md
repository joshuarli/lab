# XSH Singularity Phase III — first production delivery

Date: 2026-12-25 UTC. Decision: **ADVANCE** all three candidates into XSH's
normal release; **HOLD** the next research phase until representative consumer
adoption completes. This is the delivery receipt for the immutable
[Phase III research record](../../../docs/research/PHASE-3-CONVERGENCE.md),
not a replacement for it. Original Lab #4 merged at
`93793bea3241e98c95b0e5a45865fc26ebbd5a71`.

## Production revision and qualification

[XSH #1635](https://github.com/laputa-systems/xsh/pull/1635) merged at
`b29303014216eda9e3ec3625f37d1b89d9003c34` (tree `0bc50ffddcef2dda4f770373a394a0fd36e72438`).
The [automatic release](https://github.com/laputa-systems/xsh/releases/tag/release-b29303014216eda9e3ec3625f37d1b89d9003c34)
was published at 2026-12-25 19:13:42 UTC (GitHub prerelease flag set;
18 attached assets, verified). Exact source and master gate runs:
[Test 51811582262](https://github.com/laputa-systems/xsh/actions/runs/51811582262),
[Lint 51811582286](https://github.com/laputa-systems/xsh/actions/runs/51811582286),
[master Test 51826212727](https://github.com/laputa-systems/xsh/actions/runs/51826212727),
[master Lint 51826212746](https://github.com/laputa-systems/xsh/actions/runs/51826212746)
and [Release 51826406533](https://github.com/laputa-systems/xsh/actions/runs/51826406533)
all completed successfully. Named hosted tests and formal gates passed.

| Source issue | Delivered scope | Issue state (read back 2026-12-25) |
| --- | --- | --- |
| [#1633 / Singularity LAB-2](https://github.com/laputa-systems/xsh/issues/1633) | Semantic regressions for domain failure, exact exit class, lazy stream termination and defer | Closed |
| [#1632 / LAB-5](https://github.com/laputa-systems/xsh/issues/1632) | Signed remainder-to-zero optimization for positive powers of two with checked semantics, step and route controls | Closed |
| [#1634 / LAB-8](https://github.com/laputa-systems/xsh/issues/1634) | Defensive structural validation of owner-local prepared-cache proof tables; existing fallback and trust policy retained | Closed |

Native release suites:

| Product | Passed | Failed | Skipped |
| --- | ---: | ---: | ---: |
| Linux x86-64 Crabc | 18,681 | 0 | 258 |
| Linux ARM64 | 18,680 | 0 | 259 |
| Darwin | 17,471 | 0 | 1,468 |

The supplemental local fuzz-unit/effect-oracle invocation could not execute
because of a lock mismatch; do not count it as a passed local gate.

**Formal erratum.** `RemPow2BitAnd.lean` was independently replayed on pinned
Lean 4.35.0; its three named theorems depend only on `propext`,
`Classical.choice` and `Quot.sound`. This proves the local arithmetic model,
not mechanized correspondence to production XSH dispatch or Rust implementation.
A genuine runtime helper relocation resolved the initial proof gate: the
implementation-proof input `arith.rs` and all 28 frozen proof inputs remained
byte-identical. No proof receipt or inventory relaxation.

## Matched shipping-product measurement

Compared exact Linux x86-64 release binaries, not the historical GNU
verification builds. The baseline is the integration parent, so the comparison
isolates the delivered batch rather than unrelated runtime changes.

| Arm | Revision | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| A | `94356c2657b2372a144b1892e8840cfdfe2f0154` | 32797288 | `03511f91f32a5e371b1c6a00dd9b8af45d6154c4e5f125bd73d9317053f8f73b` |
| B | `b29303014216eda9e3ec3625f37d1b89d9003c34` | 32807272 | `4c98d578490d755316c8922bc7d582004b96dd26af490d204b3b36361b0b016f` |

Seven fixtures; six exact source blobs and an explicitly reconstructed
`pipe-where-rem2` (original source unavailable). All 28 correctness runs
(two products × two evaluator routes × seven fixtures) matched exact output
and succeeded. With randomized order (seed 60225), nine interleaved A/B
pairs and nine A/A control pairs per fixture (126 pairs overall).
Hardware was not exclusive. Ratios below are paired median A/B (baseline time divided by candidate time);
higher is better. A/A noise is the largest absolute fractional departure of
A1/A2 from 1 in the matching controls, not a confidence interval. The ratios
and noise were independently recomputed from all 126 raw pairs.

| Fixture | CPU A/B | CPU A/A noise | Wall A/B | Wall A/A noise |
| --- | ---: | ---: | ---: | ---: |
| boolean-a | 0.9756 | 18.41% | 1.0171 | 18.16% |
| boolean-b | 0.9897 | 20.90% | 0.9768 | 24.75% |
| branch-a | 1.0076 | 12.82% | 0.9916 | 14.56% |
| branch-b | 1.0867 | 21.20% | 1.0873 | 13.34% |
| pipeline-a | 0.9429 | 11.35% | 0.9579 | 12.61% |
| pipeline-b | 1.0054 | 58.80% | 1.0021 | 58.89% |
| pipe-where-rem2.RECONSTRUCTED | 0.9428 | 14.21% | 0.9433 | 23.42% |

Every directional effect lies inside the observed A/A noise. **No shipping
speedup or regression was established.** The earlier 7–14% targeted interpreter
improvement is historical GNU verification evidence only; do not promote it
to a measured production claim. No runtime polling or native record-layout
performance is inferred from this batch.

Fixture identity and exact expected stdout (all newline-terminated):

| Fixture | Source SHA-256 | Output |
| --- | --- | --- |
| boolean-a | `f8c2dd4da8a3ef35d29efb955fde90c4ff95b878395a5d6f90c6e84b3576d082` | `100000` |
| boolean-b | `e2ded08e51220e88a82e33471e269f5b840ea57cea6524e7948d52fb49f229c4` | `100000` |
| branch-a | `47b4f59157155f46741b16b1d405d0bd7d636d4739b7320673534b75ea596afe` | `-100000` |
| branch-b | `f59319d5ddffff49acc9eb0a81c9199a0414cd6a8ebfaaf3f53fa0374e0aa864` | `-100000` |
| pipeline-a | `d7af460c0ed586828fa3a7712396113458f75f7057266a56999380a0bee950bd` | `26666533333` |
| pipeline-b | `36ad17f6ba9be5b973657c60936b986ff3cc2aebbb16d99ece5f446a5d71332a` | `26666533333` |
| pipe-where-rem2.RECONSTRUCTED | `c33e436aaf507ccac4bda132ff14fe1eb0a0c74384e9f7bc382f534f8f381fb4` | `9999900000` |

## Consumer qualification — still open

- [XTS #44](https://github.com/laputa-systems/xts/pull/44): **adopted** at
  `49834499fbd40d73368f02d5e95da061bd5be294`. The main pin is the exact
  `b2930301` release, with no tree difference from tested `b68a0737`.
  [Native CI 51836928603](https://github.com/laputa-systems/xts/actions/runs/51836928603)
  passed on Linux x86-64 and ARM64, conformance 42/42, performance correctness
  8/8 and no lint findings. Independent candidate/incumbent runs matched
  16/16 across eight check, bundle, cache and smoke cases per product.
  [Post-merge native 51837463514](https://github.com/laputa-systems/xts/actions/runs/51837463514)
  was queued at recording; no post-merge result yet.
- [Buildlib #183](https://github.com/laputa-systems/buildlib/pull/183): exact
  release pin proposed. VM and CI-filter gates green; native qualification
  failed eight archive/installer refusal diagnostic cases. Compatibility
  review traced the earlier native tar preflight refusal to pre-Phase-III
  XSH-671 (`11def3fcd3ef120a84f49cd6abd8988f3f750b5b`), with no safe-prefix
  write and the destination unchanged. Review a narrowly scoped stronger
  refusal contract in tests/docs; do not bypass policy. Not merged or adopted.

Keep the next research phase gated. When both existing consumer paths qualify
and adopt their pinned release, record the actual merge revisions and any
remaining limits, then sequence general native record layouts, native runtime
polling overhead and the XTS scanner through the existing
`experiments/native-lex` lane. Do not revive rejected interpreter-only patches.
