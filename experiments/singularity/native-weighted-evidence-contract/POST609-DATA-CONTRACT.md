# Post-609 profile-weighted blocker-set objective — evidence HOLD

Read-only source and artifact check; no host access, native build/profile,
production edit, publication or owner contact.

## Exact anchors and artifact availability

- XLD d06f3bf32e12448e43a848ae01ca5e14cac66a51, evaluation/native/README.md
  Git206679f55b4620483c407fe5e78ef08b0f5bb8b5: owner reports 609/1459,
  51.00% interpreted pure/proc exclusive time, successful actual
  native-program after translator effda7ae598c3e35bfd1895e3f6eeb1b3deafb6a
  (#1751). Earlier 5f0d918f failed Rust build with same count; do not
  combine success with that failed executable. Two report commits d06f3bf
  and 4f0f6d0 are README-only. Exact owner report output SHA prefix,
  no archived full native benchmark rows or full output digest.
- Full untruncated XLD tree (389 paths) contains dev/native-coverage.sh
  fecb7617a1820030a950963877b3e9e04246d6c0 and evaluation/native/{README.md,
  bench.xsh,coverage.tsv,coverage.xsh,kernel_harness.xsh}. Initial coverage
  commit 82226ab702e3c106da7e6b65503f26eb4a230f65 adds summary TSV and tools,
  no profile JSON/compiled/refused files. Actions artifacts count0; exact
  d06f3bf workflow runs count0. Authorized current workspace no named
  XLD raw compiled/refusal/profile artifacts. This is absence in checked
  sources, not proof owner machine lacks them.
- Actual unchanged XLD source 4d893e89cdd00e2fdbe33cf77aec0c2e2da4355a,
  interpreter pin68e80f1e6; fixture manifest dev/runtime-fixture/
  inputs.x86_64.tsv Git74df008c29c3c3f9a3293a55070f291ff38558f0 unchanged
  at d06f3bf. Read all rows: 1217 unique object names, 35,138,392 bytes
  summed, all per-object SHA256 present. Actual object bytes not accessed.
- Lab 6b2a948270073159a4adea21ef1d881b9b35a294 contains old
  xld-perf/results/raw-aarch64/profile-full-aarch64.json
  Git9358468d46a92ef3cb42adde9ba083e40a6ed9da; README
  1cb707409969118d12cd14f21da511c58b938379 anchors different XLD
  c6a59fe9, 1309 ARM objects/36,718,024 bytes; wrong workload/epoch.
  Other historical x86 results are older different fixture/pin, not
  the exact post-609 native admission report. No substitution.

## Exact historical demand, not conditional unlock

Frozen evaluation/native/coverage.tsv Git675ee87dd9f421146a4c6d8ff69fce56c4789f95
contains top30 and legacy greedy results for translator35e375a97,
334/1459 and 5.40%, total62,467,031,929 ns. Of those actual ranked
functions, StmtMatch5,741,974,971 = distinct apply.relocated4,832,096,339
plus select_with_roots909,878,632. ExprPipeline6,181,720,260 contains
the identical two plus arrange.gather439,745,289. Their union is
6,181,720,260 ns, NOT 11,923,695,231. Add distinct inflate.zlib
4,406,356,742 =>10,588,077,002 ns, 16.949864% historical total.
This demonstrates overlap, does not establish actual current concurrent
admission, all required constructs, newly covered weight or savings.

## Why present tooling cannot establish complete requirement sets

Exact translator effda7ae598 experiments/native-lex/main.rs
9c81bdd0eabe925d545bd05f4b1a94965b655dd7 and translate.rs
687138be2d872e225724f7fa3913282c8920eefa remain equal at later
XSH9c93f32e875244aad954e7f51ed469bfa33a263b.
- package (main191–203): writes source/image/compiled.rs and displays
  interpreted NAME: reason, but not per-function complete reasons or edges.
- translate.rs1816–66: recursively merges callee required strings; when
  function() errors, direct display string includes visible reader refusals
  alongside first translator error, but required pushes that one error only.
  Recursion can return alone(recursion); other latent requirements omitted.
  function()1737–65 returns early through capture, result/sig, param, infer,
  emit. Reader efbbb9cf58af528286c58a154618b28fa39efa4f can replace whole
  unsupported expression/statement with Refused (e.g. record spread368,
  format522, match guard566, record target749); visible walk184–197
  cannot recover pruned nested nodes. Display + required union still not
  complete, no source-only proof of all blockers.
- coverage --top 1459 --json can return all nonzero-weight refused hotspots
  and aggregate counts, but render_json392–425 emits no complete positive/
  zero-weight function records or exact definition identity, and uses
  first-error required. read_sites253–275 ignores profile complete,
  execution status and dropped hooks; analyze282–319 matches file/start,
  then loose suffix/name or single-start fallback. Ambiguous/missing joins
  can silently match, not reliable counterfactual lineage.
- greedy main339–368 selects only rows with exactly one pending
  required construct, no pair/set search; even a solver over these
  incomplete sets cannot turn them into proven simultaneous admissions.
  Old XLD coverage.xsh 5cc0107447f2115a3b97918fde8f85ad26d92166 similarly
  parses flat display strings and sums overlapping construct incidence.
  Existing translate/package/coverage commands no admission mask that
  implements actual absent constructs or recovers all reasons.

## Actionable exact data receipt contract for owner

1. Pin XLD source tree4d893e8 and every source blob; actual interpreter,
   translator refs, build and image/toolchain digests; fixture manifest
   Git74df008c and actual verified 1217 object hashes; full CLI argv
   and workload identity. Save complete original JSON profile, SHA256
   and explicit status0/complete=true/zero dropped, raw unobserved
   counts, actual output/status. Use only pure/proc exclusive ns,
   aggregate same identity across call sites, denominator retains
   unmatched exclusive time.
2. Emit **all 1459** translator observations, not just hotspots:
   stable function ID = canonical repository-relative module path +
   exact source blob + definition start/end + callable kind (record
   package index/name only descriptive); compiled/denied/unknown; every
   direct diagnostic with source/phase and provenance, required set
   and explicit completeness status; exact resolved caller/callee graph
   (including recursive SCCs, unmodeled indirect calls), no guessed
   path/name/start match. Profile identity joins exact, duplicates/
   ambiguities explicit with counts and weights.
3. Complete blocker sets demand either a verified multi-pass
   diagnostic traversal that does not prune masked failures and
   models dependencies, or actual qualified counterfactual translation
   with admitted changes. Independent ordinary controls: two physically
   distinct direct blockers in one source plus blocked callee, nested
   hidden reader rejection and latent typed lowering failure, recursive
   SCC, same name/different source and ambiguous span refusal. Single/
   combined treatment must preserve actual source/output/error behavior.
   A first blocker or partial set can be listed as lower-information
   demand, not asserted sufficient. Never infer all reasons by unioning
   textual incidence or pretending unknown means none.
4. Prefer direct empirical treatment after owner measured tranche:
   actual compiled set and raw refused data for unchanged exact source
   at baseline versus exact verified translator treatment (same profile
   denominator). Unique newly covered or lost IDs, exclusive time
   each once. Keep unmatched/unknown in denominator, exclude from
   confirmed unlock. For proposed combinations require complete
   per-function necessary+sufficient admission proof AND transitive
   dependency closure; otherwise report HOLD. No compounded percentages.
5. Build and execute actual unchanged linker separately for any
   production/economic promotion; preserve exact output SHA256 (full),
   size, status both arms, artifact digest, raw ABBA receipts and host
   noise. Existing bench.xsh b223aec74f4ec87aae18a28647dfa804f6a37785
   records exit/size/hash/usage, does not enforce parity in source;
   owner report manually checks. Weighted exclusive fraction not
   realized wall or crossing overhead.

Disposition: exact current per-function weighted admission matrix and
complete simultaneous blocker sets absent from checked available evidence.
No new numeric counterfactual/optimization, no unnecessary rerun, owner
coordinator would need exact receipt above.
