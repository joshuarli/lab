# LAB-20 preregistration: real native package invalidation
Frozen before any new package run (2026-12-27 UTC).

## Hypothesis and disproof
For unchanged source, exact emitter and environment, re-running the real
native package entry point should reproduce all payload bytes and refusal
rows. Publishing only changed staged payloads should preserve inode, size
and nanosecond mtime for identical bytes, without falsely retaining changed
artifacts. Actual local source edits may cascade through global indexes and
spans; quantify rather than promise fine-grained caching. Any byte mismatch
between a candidate publication and the fresh checked package, incorrect
fixture result, omitted tamper detection or nondeterministic same-input
result rejects the candidate. No independent full build, link or performance
claim is allowed by this design.

## Inputs
- XTS `296bb3346211fa91a6b28aeca644ea636430ac5c`, exact codeload archive
  SHA-256 `bdde57014a1eab1e9d38f08740df59dc3d599c02ac51bdebb758b02c27a09fe0`.
  Scanner `src/scanner/scanner.xsh` SHA-256
  `fab47733a0945e05dc84c56c60c101be78666e47215a17830d6ae7792b2da2ca`.
  Extract into owned, fixed absolute directory from verified archive.
- XSH4201 baseline existing native-lex SHA-256
  `abb8fc999fa2ef93d94d3d65fc6d37fb1902aa3eefa85cff05addcc4eb607218`;
  MIR candidate existing native-lex SHA-256
  `d51b566032d61a0c485095e72dfa23efaeec753799040bd922e12cc7339ad9fc`.
  Both are exact pinned Rust nightly 5b7b37aef, GNU x86-64 verification
  products; candidate is prior reviewed isolated Tranche A, not master,
  shipping product, or proof of newer runtime.
- Independent published static Crabc4201 x86 interpreter SHA-256
  `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`.
  Tool hashes checked before/after; shell utilities used only for local
  research orchestration. No Cargo or Forge new work.
- CLI actual `native-lex package src/xts.xsh <existing-directory>`, from
  same fixed XTS cwd/environment for each arm; set XSH_MODULE_PATH to
  extracted source root, XSH_PREPARED_CACHE=off, LC_ALL=C, isolated HOME.
  Direct GNU baseline anchor and MIR candidate are different emitters:
  compare image/sources and admission identities, not identical compiled.rs.
  All primary mutation comparisons use the same candidate emitter.
- Source inspection and existing receipts only before registration; historical
  `image/sources` may depend on cwd, so require equality within this run, not
  historical packaging paths.

## Method, exact edit sequence and controls
1. Fresh pristine baseline-emitter anchor; fresh MIR package into direct
   output D; repeat exact MIR package into D after >=20ms; capture status,
   stdout/refusals, time/CPU/max RSS (descriptive only), all three SHA-256,
   inode/size and ns mtime before/after. Verify byte equality. 
2. Initialize owned candidate publication P from D. MIR package fresh into
   staging S, compare every payload byte and hash against D; stage manifest
   accepted only for exact known emitter/source graph/three payload hashes.
   Prototype publisher checks manifest before any mutation, retains identical
   regular files byte-for-byte, replaces changed regular files by staged
   content; isolated single writer/no live reader. Capture stats before/after
   and equal fresh hashes. Retain output hashes and refuse damaged stage
   before publication. This does not skip checking/preparing/generating.
3. On independently restored original scanner bytes, insert exactly
   `# LAB20 comment-only span shift\n` before
   `export pure identifier_part(c: Str, initial: Bool) -> Bool {`.
   Fresh package, compare and apply conditional stage, all three output
   hashes must match fresh. Check unchanged interpreter fixture result.
4. Restore exact scanner bytes, repackage pristine and validate equality
   with initial pristine. Then replace exactly one
   `return true when !initial and n >= 48 and n <= 57` with
   `return true when !initial and n >= 48 and n <= 56` (same-length actual
   admitted function behavior change; isolated only). Fresh package and
   compare; independent interpreter fixture must change continuation of
   "9" to false while "8" stays true. Restore scanner and repackage pristine.
5. On restored original, add third default parameter to this function:
   `export pure identifier_part(c: Str, initial: Bool, allow_digit: Bool = true) -> Bool {`
   and change its first return condition to
   `return true when !initial and allow_digit and n >= 48 and n <= 57`.
   Existing calls omit default; interpreter default must preserve original
   values, explicit `allow_digit: false` must reject continuation "9".
   Fresh package, compare admission counts/identity/changed generated function
   bodies and global image tables. A refusal is recorded, not suppressed.
6. Restore pristine scanner and run one last actual package; require identical
   original source and fresh package hashes. Record all changed/generated
   file identities and counts (function text blocks with global indices are
   descriptive, not a safe compile unit). On a private stage copy, append a
   byte to compiled.rs after manifest; hash check must reject before any
   destination change; verify publication still exactly original. Never
   execute damaged package.
7. For each mutated source, the independent interpreter witness imports
   actual scanner, calls identifier_part("9", false), identifier_part("8",
   false), identifier_part("9", true), identifier_part("$", true), and the
   newly explicit third argument only in interface arm. No test source is
   part of actual XTS package graph. Actual package success means existing
   preparation/verifier accepted all entry source; no claim linked execution
   of mutated native code.

## Must hold
All exact source hashes and tool hashes verified; every consecutive pristine
package same bytes and admission; candidate publication after valid stages
equals fresh generated bytes; unchanged bytes preserve identity/timestamp
in candidate, tamper must refuse before destination mutation; actual source
interpreter oracle outputs exact. No cache of compiled code reused on only
name/index, no trust sidecar, no solving mismatch by editing the verifier.
We keep global file order and recognize compound image/source/code binding.
No external actions, no real consumer repin, no unapproved spend.

## Budget and stop criteria
At most 10 actual whole-XTS package invocations (anchor, D1, D2, S1,
comment, restore1, body, restore2, interface, final),
10 independent small interpreter invocations max, serial low priority after
shared lane coordination, <=3 minutes aggregate package wall time or first
failed invariant. No rustc build/links, no model calls. Stop if resource
contention or exact #1711/#1709 delivery requires attention. If an input cannot
be obtained, report blocked rather than swap it.

## Decision rule
Refine toward an isolated write-if-content-different product proposal only if
all unchanged bytes preserve stats and every changed valid stage matches
fresh exact artifacts with zero false reuse, all restores/oracles/tamper
controls pass. A changed payload on identical inputs or any stale/admission/
oracle failure -> reject or inconclusive with raw evidence; no performance
inference. A no-op gain in IDE/CI cannot be claimed until separate matched
real Cargo/Forge full executable build/run, including signature and
dependency invalidation, with exact shipping static product and Full
verification. Shard cache remains deferred absent stable per-unit identity
and cross-unit semantic verification.


## Execution deviations (append-only)
- First launch precondition failed before any emitter invocation: Dot Cloud lacks external `/usr/bin/time` (exit 127 from timeout; exact anchor output empty). No package or candidate result was produced. Preserve failed log; use Bash built-in elapsed/user/sys timing instead (no max RSS report) in a fresh isolated workspace. Same preregistered package/oracle/byte/mtime controls and call budget; no eligibility or decision change.
