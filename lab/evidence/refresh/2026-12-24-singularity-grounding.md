# 2026-12-24 XSH Singularity v2: source grounding, paper map and resume state

Single living page for the campaign. It holds pins, verdicts and the map from
papers to tasks; question and design live in `docs/research/LAB-<n>`. Update
in place; do not fork roadmaps.

## Pins (inspected 2026-12-24 ~18:13 PST, shallow clones)

| Repo | Anchor in brief | Live HEAD | Note |
| --- | --- | --- | --- |
| xsh | `93f6b993` | `93f6b993363e156332401516cb284a055220232c` | unchanged; one open PR, #1576 (FsFile locks), unrelated |
| stuff | `2f8d56ac` | `2f8d56ace660891aa741fbb2bfb5c7b9f8ee5b47` | unchanged |
| lab | `2f5c35ad` | `e14ad0297c29e958ad52038c8d9307c224600bb7` | moved: luna repair and sol replay commits |
| usr | `231b566e` | `57e522fe34ba9982add82dd1b18655526f8f0d36` | moved |
| xfx, forge, freight, buildlib, laputa, xts, xsqlite, xgit, xmcp, big-pile-of-xsh, crabc | not cloned | to pin when a task consumes them | |

Latest XSH release: `release-36d6927d690a1cff29f300c1b5cd4e19c5e3b39f`
(2026-12-25T01:21Z, commit dated 2026-12-24 15:48 PST). Assets: xsh, xsht, xshi
for x86_64 and aarch64 musl plus core tarball and SHA256SUMS. Newer master
commits (including `93f6b993`) have a Release workflow still in progress.

## Stabilization exit (roadmap "What is left", owner 2026-12-24)

| Requirement | Verdict | Evidence |
| --- | --- | --- |
| 1. XSH-633 fixed | **Fixed on master.** `d5b37394` "let an err source leave like a failed pull" (2026-12-24 21:26 UTC); ancestor of release `36d6927d`; follow-ups `95eb24b7`, `433b3b1e` | `git merge-base --is-ancestor d5b37394 36d6927d` |
| 2. Release with all Linux packages passing | **Not established.** Release `36d6927d` exists, contains the fix and has packages for both Linux architectures; no record that qualification of every package passed | needs the release workflow's package-qualification result |
| 3. Stuff, Buildlib, Laputa acceptance on that release; deferred platform dispositions written down | **Not established.** Roadmap still lists these as pending; no acceptance or disposition record found in xsh or stuff docs | search of `docs/roadmap.md` |

**Conclusion: the exit is not demonstrated as met.** Do not reopen or extend the gate.
Native implementation (LAB-3 steps 2 to 4) waits for the owner or stabilization
lane to record items 2 and 3. Permitted now: source study, profiling, design
comparison, isolated non-production probes.

## Existing decisions respected (not rediscovered)
Query-based compiler, effect handlers, trailing blocks rejected; typed HTML not
active; broad proof expansion paused; size work after stabilization; xsh/xshi
consolidation owned elsewhere; XSH-in-XSH parked; lexer is a backend workload
only; `xsht fmt` human-only (never invoked here); no paid spend, no local
inference, no weight downloads.

## Existing machinery found (overlap, to extend not duplicate)
`dev/route_differential.xsh`, `dev/fuzz.xsh`, `dev/fuzz_paths.xsh`,
`dev/verify/binary/fuzz` (checked integer ops), `tests/xsh/full-inference-{generated,metamorphic}.xsh`,
`experiments/millipede-arith` (Lean), `docs/design/egraph-feasibility.md`,
`docs/rfc/XSH-483-proof-carrying-prepared-images.md`, `formal/` with
`coverage.json`, `xsht runtime-stats`, lab's registered-design practice.
Inventory result (2026-12-24, xsh `93f6b993`):
- **No lexer written in XSH exists** in xsh, and a code search of xts,
  big-pile-of-xsh, stuff and xsh found none. The native-campaign lexer workload
  still has to be authored by that campaign's owner; LAB-3 does not author it
  and cannot take lexer measurements until it exists. Until then LAB-3 uses
  the smaller existing XSH programs the roadmap names (catalog and world-plan
  workloads) for the census only.
- **No Bun AOT architecture analysis document found** in xsh. The roadmap
  only mentions Bun in unrelated allocator, size and text-processing items.
  LAB-3 step 1 must produce it from Bun's public sources.
- **Existing generator + independent reference evaluator + reducer found in
  `crates/xsh-fuzz/`** (`src/generator.rs`, `src/eval.rs`, `src/shrink.rs:L116`
  `shrink_program` / `L172` `shrink_text`, `src/driver.rs:L65` `minimize`,
  `src/main.rs:L116-L131` `reduce`). LAB-2 extends this rather than building a
  new generator or reducer.
- **Malformed-IR and forged-evidence tests located** (see
  `2026-12-24-lab2-inventory.md` items 14–15): `payload_store_conformance.rs`,
  `full.rs`, `program_image.rs`, `formal_bridge/raw_full.rs`, and
  `tests/runtime/prepared_cache.rs`. Inventory confirmed one unexercised
  forgery vector: resealed tampered `in_place`/`ImmediateRow` proof tables
  accepted as `ImageProof::Trusted` when `XSH_PREPARED_CACHE_ORACLE` is unset.
- usr's [`tools/experiment`](https://github.com/joshuarli/usr/blob/57e522fe34ba9982add82dd1b18655526f8f0d36/tools/experiment/README.md)
  is the fleet's executable experiment contract (committed definition,
  snapshot, remeasure accepted baseline, no model calls). LAB-2, LAB-3 and
  LAB-5 measurement runs use it rather than a new runner.

## Paper to task map

| Paper | Task | Smallest falsifiable experiment | Decision it changes |
| --- | --- | --- | --- |
| Csmith, EMI, Alive2 | LAB-2 | seeded wrong-code mutations all detected, minimized | whether one driver suffices |
| Copy-and-Patch, Deegen | LAB-3 | stencil versus Cranelift versus generated Rust on the lexer | first backend for native slice |
| Perceus, Counting Immutable Beans | LAB-4 | allocation/RC attribution then static removal count | which ownership inference to RFC |
| AlphaEvolve, FunSearch, Souper, STOKE, egg | LAB-5 | one admitted improving rewrite in scalar domain | keep search offline or drop domain |
| Paper-anchor hypothesis | LAB-6 | A/B/C matched arms | usr instruction practice (blocked) |
| Stream Fusion | to file after LAB-2 | filter-map-reduce kernel fused, pull counts and cleanup preserved | fusion rules to retain |
| XSH-483, PCC, Adapton, Build Systems a la Carte | to file after re-attribution | reproduce 80 to 100% decode/verify share on live tree | whether any artifact change is warranted |
| Alive2, CakeML | to file with first LAB-5 candidate | one transformation with source/target semantics in Lean | focused proof viability |
| Diverse Double-Compiling | long-term constraint | none | none (parked) |

Unfiled work is deliberately not pre-registered; file when its prerequisite
evidence exists, in the order of the brief's section 22.

## Coordinator brief (for the agy Neon coordinator)

Launch phrase: **"Resume XSH Singularity v2."** Read this page, then the five
tasks, then `docs/roadmap.md` Status. Nothing else is required to start.

**How to run it (usr conventions, `usr@57e522fe`):**
- Coordinator is Neon (`gemini-4-neon-medium`; `-high` only for hard semantic
  calls). Delegated workers are Helium pins only (`usr-scout` medium, `usr-mechanic`
  low, `usr-worker` high, `usr-expert` xhigh) through `orchestrate`; Neon is not
  a delegated worker. Record the actual model ID and effort from the launch
  command in each evidence page, never a display label.
- Apply `campaign-plan` and `campaign-preflight` discipline: every milestone has
  a closing set (test ids, programs) committed before work on it; an agent
  never grades itself on a set it chose; progress is a committed baseline plus a
  command that recomputes it and fails on loss; owner checkpoints at milestone
  boundaries (draft next tickets and stop); a fresh-context reviewer
  (`review`, ideally a stronger model) at each gate; stuck bound of 3 sessions
  without the leading metric moving, then park with what was learned.
- Apply `hillclimb` and `test-pyramid` only after correctness closes; `simplify`
  on any proposed machinery; `ultrareview` is explicit-only.
- Commits: `type(scope): lowercase imperative subject`, at most 72 characters,
  no trailing period. One logical change per commit. Batch small changes
  into one PR (xsh `AGENTS.md`). Never run `xsht fmt`. Add no Python or
  TypeScript files in usr or fleet tooling; write automation in XSH.
- Keep one full native suite running at a time; use CPU slot and host admission
  (usr `docs/cpu-slot.md`, `docs/host-admission.md`) for heavy jobs; no timing
  runs while another worker runs.
- Do not touch another campaign's worktree; xsh PRs open only for large or
  owner-decision changes.

**Lanes (independent; run in this order of value):**
1. LAB-2 (inventory, then missing generator families, reducer, mutations). Unblocked.
2. LAB-4 attribution on the pinned portfolio. Unblocked; read-only profiling.
3. LAB-3 steps 1 and 2 (IR census, Bun AOT analysis, generated-Rust oracle on
   existing programs). Native emission waits on the stabilization exit and on
   the lexer workload existing.
4. LAB-5 deterministic enumeration in the scalar domain once LAB-2 has an
   evaluator with a passing mutation suite.
5. File next: stream fusion (after LAB-2), preparation re-attribution
   (XSH-483, reproduce the 80 to 100% share first), focused translation
   validation (with the first LAB-5 candidate), footprint (after stabilization).

**Mechanical next step:** the lowest-numbered open task whose "Open questions"
holds no blocker; within it, its lowest unfinished Method step. Register the
design page in this directory before that step's first run.

**Stop and ask the owner when:** a step needs model spend, local inference,
paid machines, host configuration changes, a production merge, a gate change,
or another campaign's files; when stabilization items 2 and 3 get recorded
(re-check each session; the native lane unlocks then); at each task's Decision
before filing downstream tickets.

**Guards against self-deception:** evaluator, mutation list and sealed seeds
sit in a path candidates cannot write; thresholds are fixed in the registration
page before the run and amended only by appended deviations; a candidate that
improves a number by narrowing scope is rejected by the admission rule.

## Resume state
1. Done: grounding; LAB-2 to LAB-6 filed; LAB-2 step 1 inventory completed and
   independently reviewed (`2026-12-24-lab2-inventory.md`); LAB-2 step 2
   registered (`2026-12-24-lab2-step2-harness.md`).
2. Next: execute LAB-2 step 2 (extend `crates/xsh-fuzz` for `Flow::Domain` +
   lazy `FnKind::Stream`, add item 15 resealed-proof-table negative control,
   and wire the 15-mutation closing set in an isolated research worktree); in
   parallel, register LAB-4 step 1 attribution design.
3. Blockers: items 2 and 3 of the stabilization exit unrecorded (re-checked
   2026-12-25 UTC: `xsh@93f6b993` Release workflow still in progress); no paid
   authorization (LAB-5 model proposer, LAB-6); XSH-lexer workload does not exist
   yet; primary sources not yet re-read for exact paper claims (LAB-3, LAB-4).
