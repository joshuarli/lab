# XSH Singularity Phase III — first production delivery

Date: 2026-12-25 UTC. Decision: **ADVANCE** all three candidates into XSH's
normal release and representative consumer adoption (complete). Continue the
existing native-program delivery work under its owners; no new exploratory
campaign. This is the delivery receipt for the immutable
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

## Bounded amplified shipping-product replay

A separate 10× derivation replaced `range(200000)` with `range(2000000)`
once in each of the seven earlier fixtures; the pipe-rem2 fixture remains a
reconstruction. This is not a replication of the original inputs. Same exact
release binaries and ratio definitions as above; 28/28 correctness cells,
seven rounds, 49 A/B pairs and 49 A/A controls (196 timed subprocesses),
231 s total under the 480 s cap. Linux x86-64, Xeon Platinum 8573C, CPU 6,
non-exclusive; pre-run sampled CPU busy 0%, load average 0.653 → 1.089.
Independently recomputed all 98 pairs from the raw record.

| Fixture | CPU A/B | CPU A/A noise | Wall A/B | Wall A/A noise |
| --- | ---: | ---: | ---: | ---: |
| boolean-a | 1.1108 | 12.28% | 1.0914 | 11.56% |
| boolean-b | 1.0279 | 6.49% | 1.0299 | 5.98% |
| branch-a | 1.0074 | 20.40% | 1.0109 | 21.26% |
| branch-b | 1.1177 | 4.24% | 1.1199 | 5.94% |
| pipeline-a | 1.0124 | 16.62% | 1.0307 | 15.09% |
| pipeline-b | 0.9220 | 31.58% | 0.9103 | 31.60% |
| pipe-where-rem2.RECONSTRUCTED | 0.9939 | 23.91% | 0.9772 | 24.75% |

Only amplified `branch-b` exceeds observed A/A noise in both metrics.
Median CPU times A/B were 326.47/287.98 ms; median wall 331.04/289.60 ms.
Every CPU pair favored the candidate (A/B 1.057–1.159). Its paired median
ratio implies **10.5% lower CPU time**, specifically for this amplified
branch workload. The other six amplified workloads remain inconclusive;
all seven original workloads remain inconclusive. No general release
speedup or regression is established.

Amplified fixture SHA-256 and exact expected stdout (newline-terminated):

| Fixture | SHA-256 | Output |
| --- | --- | --- |
| boolean-a | `5e14f02b9ddf51d7207a845cd9a890dbc4f7fba15626f793a1919afd2c57e5fc` | `1000000` |
| boolean-b | `2a9ea1c94673b3597751a55fbe2d2e9b0870220a324f85ca53344700e550c874` | `1000000` |
| branch-a | `d65cd837d0fae5aa2411394c6bfe05d172f45c8c64bb9311dd1e63916ef5bd3a` | `-1000000` |
| branch-b | `052e708643d3a051de008b6d4ee19f35701fcf4290b44c017dbbf0b75ab7b9ed` | `-1000000` |
| pipeline-a | `82863452b59df5d3df99094e956fe9bd8e589ca4708f163818d0b6688fb358e6` | `2666665333333` |
| pipeline-b | `a01fd8a4ef7c726a803ab4f7236878a285013548f795392befb81cd1992faeeb` | `2666665333333` |
| pipe-where-rem2.RECONSTRUCTED | `51e56b20b5c90c95b9bc42967074c1641a8fdcdb5cda49aa42067c4f36c11896` | `999999000000` |

## Consumer qualification — adopted

- [XTS #44](https://github.com/laputa-systems/xts/pull/44): **adopted** at
  `49834499fbd40d73368f02d5e95da061bd5be294`. The main pin is the exact
  `b2930301` release, with no tree difference from tested `b68a0737`.
  [Native CI 51836928603](https://github.com/laputa-systems/xts/actions/runs/51836928603)
  passed on Linux x86-64 and ARM64, conformance 42/42, performance correctness
  8/8 and no lint findings. Independent candidate/incumbent runs matched
  16/16 across eight check, bundle, cache and smoke cases per product.
  [Post-merge native 51837463514](https://github.com/laputa-systems/xts/actions/runs/51837463514)
  passed on both architectures.
- [Buildlib #183](https://github.com/laputa-systems/buildlib/pull/183):
  **adopted** at `30feb1335e2b1e4d27239a8ebb9aed428e11d877`, tree
  `b6beb3ccff88b26fb7107522218a0a119edb5132`, no tree difference from
  qualified `50e7363c`. Initial native qualification failed eight refusal
  diagnostic cases. Compatibility review traced the earlier native tar
  preflight refusal to pre-Phase-III XSH-671
  (`11def3fcd3ef120a84f49cd6abd8988f3f750b5b`). The accepted change pins the
  exact release and adjusts only tests for the typed earlier prewrite refusal:
  destination and original links unchanged, existing archive corpus 116/116,
  no safeguard changes. [PR native/VM/filter Test 51837729671](https://github.com/laputa-systems/buildlib/actions/runs/51837729671)
  passed both native architectures (578 pass, 0 fail, 1 skip each), VM and
  CI-filter green; mutation baseline passed with zero generated mutants
  (no mutation-kill claim). [Setup 51837729678](https://github.com/laputa-systems/buildlib/actions/runs/51837729678)
  passed all 16 jobs, [Lint 51837729695](https://github.com/laputa-systems/buildlib/actions/runs/51837729695)
  and [ZXSH 51837729666](https://github.com/laputa-systems/buildlib/actions/runs/51837729666)
  passed. [Post-merge Test 51838345425](https://github.com/laputa-systems/buildlib/actions/runs/51838345425)
  and [Lint 51838345460](https://github.com/laputa-systems/buildlib/actions/runs/51838345460)
  passed. [Post-merge setup 51838345457](https://github.com/laputa-systems/buildlib/actions/runs/51838345457)
  completed with workflow conclusion failure: queued Xcode 27 install was
  canceled and the remaining dependent cached matrix job skipped. Both Linux
  static cold/cached pairs, other Linux installs (Ubuntu x86-64/ARM64 and
  Alpine), Forge save/exact restore, Kache store and removed-Python-executor
  refusal passed. This is not a full post-merge setup-matrix pass. The exact
  PR setup matrix and post-merge native Test/Lint remain green; the settled
  macOS cancel does not block or require a rerun for Linux adoption.

Adoption tickets [XTS #43](https://github.com/laputa-systems/xts/issues/43)
and [Buildlib #182](https://github.com/laputa-systems/buildlib/issues/182)
closed completed; their claims and all three XSH source claims cleared.
The representative adoption gate is met.

## Representative consumer matched-product measurements

Both comparisons use the actual prior consumer pin (A) and adopted XSH
`b2930301` release (B), on identical source within each consumer. They compare
whole release intervals, **not isolated effects of the Lab patches**. Child
CPU (user+system) and monotonic wall time are paired median **B/A (lower is
better)** for the tables in this section, unlike the A/B ratios above.
Each accepted cell uses seven randomized serial A/B or B/A pairs and seven
interleaved A/A pairs. A/A noise is max absolute deviation of second/first
from one, not a confidence interval. Official Linux x86-64 static products
(musl-target artifact names), Xeon Platinum 8573C, virtual host CPU 6 for
XTS and CPU 7 for Buildlib. Physical exclusivity
not established. All raw paired ratios and noise were independently recomputed.

### Buildlib

Both arms ran unchanged pre-adoption source
`0a9abdc98cc8f019f9021e7c0fa418aa03f62c1b`, tree `94f82d3d3ca70eba8f1c122f3f8483f39ed76a66`;
the timed entry blobs are unchanged in adopted #183. Actual incumbent
`93f6b993363e156332401516cb284a055220232c`; both official xsh/xsht assets
checksum-verified. Candidate xsh SHA-256 as above; candidate xsht
`8083ce60ddf32bf51e7036a4b2a30a996f99e1eebede9d4e1d82bdfced582fa7`.
Incumbent xsh/xsht SHA-256:
`bd5d667a3caeac9436e88d15d434c6d96246ff31f9a1168ba9d157ca93b8d43f`,
`2c272fcce0cf19f41a8fa4b978237fd88b85bfbfc21893d3f47b41be2344be2c`.

Actual commands: ci-filter paths, task plan lint JSON, package XSH modules
and `xsht check --format json .` (72 files). All accepted runs matched status
and output; only durations on the native-check stderr timing line normalized.
The package archive was byte-identical (SHA-256
`a33943d14397ad8fa8264a9181f3480fa891e170479dedc528b75acef5a86fe9`).
Off means prepared cache disabled, not cold filesystem. Warm used distinct
owner-private per-product/workload caches with preflight hit/trusted receipts;
earlier non-private warm measurements with store failure were excluded.
Amplified warm samples sum ten invocations, not ten independent observations.
No network/build timed. Ten accepted cells (70 A/B + 70 A/A pairs).

| Mode | Workload | CPU B/A | CPU A/A noise | Wall B/A | Wall A/A noise |
| --- | --- | ---: | ---: | ---: | ---: |
| off | ci_filter_paths | 1.0179 | 12.45% | 1.0239 | 15.29% |
| off | task_plan_lint | 1.0162 | 12.49% | 1.0363 | 10.07% |
| off | package_modules | 1.0519 | 23.37% | 1.0478 | 26.35% |
| off | native_lint | 0.9956 | 28.72% | 0.9961 | 28.74% |
| warm | ci_filter_paths | 1.1293 | 40.04% | 1.0794 | 35.50% |
| warm | task_plan_lint | 1.0257 | 35.63% | 1.1796 | 33.67% |
| warm | package_modules | 0.9806 | 44.99% | 0.9769 | 50.26% |
| warm ×10 | ci_filter_paths | 1.0887 | 36.61% | 1.0759 | 34.14% |
| warm ×10 | task_plan_lint | 1.0433 | 45.41% | 1.0287 | 45.65% |
| warm ×10 | package_modules | 1.0917 | 34.30% | 1.0882 | 33.47% |

Native 72-file checking is near paired median parity. Amplified warm
commands trend 4–9% slower in CPU, but all effects are within A/A noise;
neither a robust improvement nor regression was established. Not proof of
non-inferiority. Raw timing JSON SHA-256 (off / private warm / amplified warm):
`dfe485a611363523de37afc26a8f06b696d3bf3cbc55d44ffa688761f75bf66f`,
`7c03318c6793c6ea00b8e5c4e914a5981faaf6050754cc9225921aca7ae4b92a`,
`a5dbda3e271f04cefa32f1f3f16f2fa6acadf8e67fb0fad505a5c55ae276b0c6`.

### XTS

Both arms used exact qualified #47 source
`85b4043684c064d1d2076dcbde07471913ae750c`, tree
`7d2dd50895ed0f222d0118c58f54f2a5bb5b70c0`, unchanged source for all timing.
Incumbent official XTS pin `be6de06694f173768f54a60d178e327a070ff3aa`
xsh/xsht SHA-256:
`0bedcd24457e53cb6f6ca82644128256839baa413cc4820b1eb7e63d145b0714`,
`c0d74b4535638437220895a83e4ed87c9aecd5161be4a993c4eef088bbcb4fde`.
Same candidate pair as Buildlib. Prepared cache off; ordinary route,
naturally warming filesystem cache. Actual `dev/scanner-oracle.xsh`,
`src/xts.xsh -- bundle --check tests/multiple`, `tests/parser.xsh`,
`tests/emit.xsh`. Fifty-six pairs, 112/112 timed subprocesses exact: successful
status, empty stderr and preflight stdout digest. Bundle SHA-256
`8d4cd92705408e0d416797b454ca5000a19e0f84de86eaae24b2f3099bce78f1`;
scanner oracle `df3153e36880951932e579e7f1a3bd64370f259f1b308a39a7fac32b19946774`.
Tinyspy was refused identically by both releases on #47 and prior adopted
source `49834499fbd40d73368f02d5e95da061bd5be294` (emitted internal.ts
code/source map mismatch, status 1); explicitly excluded from timing,
not a candidate-specific regression, no expectation edited.

| Workload | CPU B/A | CPU A/A noise | Wall B/A | Wall A/A noise |
| --- | ---: | ---: | ---: | ---: |
| oracle | 1.0794 | 50.58% | 1.0777 | 50.00% |
| bundle | 1.0073 | 29.77% | 1.0061 | 29.90% |
| parser | 1.0775 | 71.90% | 1.0769 | 72.54% |
| emit | 0.9568 | 36.81% | 0.9621 | 43.87% |

All differences inside corresponding control noise. No measured robust
release improvement or regression established. Raw paired JSONL SHA-256
`9e426db1d9205aac2965635675d2d5ea3fd1cdee96b9f5b5842e107cd9cafb92`;
summary `0ce55b47b7cb82a82f19d8d9b21403d1f9e1d4b212e8567685c901a7ea0327f1`;
preflight `96e3261d1c8f234f3b0996a2997a1b3b5f17ccf9a2d5d402880907efee907a26`.

Separate later consumer state: [XTS #51](https://github.com/laputa-systems/xts/pull/51)
merged `11921012ab31418ac643b7ed3be14bf327a208a7`, refreshing the scanner
oracle to all 44 Cursor fields after frontend growth. Both Linux native
architectures passed 42/42 conformance and 8/8 performance correctness;
this is not the #47 matched timing source or an executed native-compiled
scanner result.

Next: continue existing native-program work in `experiments/native-lex`.
[XSH #1655](https://github.com/laputa-systems/xsh/issues/1655) is claimed
and its bounded concrete-record integration is in progress; feature check
passed, native regeneration and qualification pending. The original
whole-program owner branch is unchanged. [XSH #1656](https://github.com/laputa-systems/xsh/issues/1656)
remains the independent polling-cost slice with exact checkpoint cadence,
ordered interruption semantics, spans and outcomes; its [PR #1657](https://github.com/laputa-systems/xsh/pull/1657)
is on **HOLD** and returned to draft. No countdown or translator changes
in the polling lane. [XSH #1660](https://github.com/laputa-systems/xsh/issues/1660)
is implementing an opt-in pinned native qualification lane, not yet qualified.
[XTS #45](https://github.com/laputa-systems/xts/issues/45) is unclaimed and
dependency-blocked until the stabilized whole-program native boundary and
qualified record layouts are available. Do not assign a competing
implementation, revive rejected interpreter-only patches, or start a new
exploratory campaign.
