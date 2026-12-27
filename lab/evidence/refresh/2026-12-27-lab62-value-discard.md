# LAB-62 preregistration: explicit successful payload discard

[Task](../../../docs/research/LAB-62-value-discard.md).
Prior guidance study 2026-12-22 concerns nested try returning a Result as
data, not ordinary success payload discard after propagation. The
subtraction and typed failure studies do not answer this precise
case. No duplicate mechanism experiment.

## Hypothesis and disproof

The older exposed actual Luna corpus contains three check.ignored-result
programs, each a side-effectful Result[non-Unit] method statement already
using ?. Two accepted counterparts appear exactly one explicit
discard insertion, the third incorporates other changes. If current
checker emits the same structured replacement at the exact source span,
an already-available deterministic correction exists for these actual
slips and no new grammar is necessary. This is not evidence of model
repair success. Raw Result discard suppresses failure; simply treating
all non-Unit statements as discardable would hide lost copy updates,
ignored booleans, guard behavior, error propagation, or a top-level
integer used as exit status. The existing signature-level exception
for test.expect is intentional, not generic inferred discard.

Latest pre5 aggregate is exposed but individual source is unavailable.
It reports 25 rejected first programs and other causes, not these three
older source rows. Do not attribute this older exact result to pre5 or
claim a fresh Luna run. Source sweep of the 38 exposed Luna pre4 records
in release-ba7e3f2c yields exactly these three for this code; earlier
negation/line and immutable studies are distinct.

## Frozen inputs

- Lab base e775f9446a0336d052628705e290eddccb2fe239.
  Existing exposed release-ba7e3f2c JSONL
  66a696436362ff922cbdda9b76c5b1912e864445280a2b2710bbc1c970c0c8dc;
  cases.json 5085e00f8ba4695549cd76147ccc6f1409b1d0976e8410a0e635c509bd07e7b8.
  [Selection](assets/lab62-value-discard/selection.tsv) pins all
  three original/accepted source bytes and the exact svc module.
  Two single-change pairs image-promote-2 and release-assets-1;
  image-promote-3 also changes bindings and duplicate names. All
  selected submitted programs are historical reject, not observed
  wrong effect execution. Service signatures:
  images_tag_set -> Result[Tag,Error], releases_publish ->
  Result[Published,Error]. No service or author code execution.
- Released XSH4201
  4201fdd5ccafb958839a81aa25558a671ed31d9c, x86-64 Crabc xsh SHA
  67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
  xsht SHA 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
  Current XSH ff1c5833289462e40959fb4693743d6e137d8235, same
  stmt.rs checker blob both releases 3607c904deaf70884ef94c1ef72cbe6f85c6f866,
  call.rs f26e3874684d59fed6a623e37bfe7eb5484c1c9d,
  SPEC 87451d5087f31484f99752149397312b863c1f1e,
  agent guide 5cfe2ac67d3f588acadcc248584da38b3a21225b.
  Current signature registry modules.rs
  34880fa9c743e6df8f43de4414bee672fbee84b7 vs release
  43d08dd7cdb944c5145e1d92d91cff8d0280f9b5; exact test.expect
  discardable:true is unchanged. Checker reject_discarded_value
  allows Unit / Result[Unit] and marked discardable unwrapped success,
  has separate Bool diagnostic and final top-level Int status exception.
  Offers insertion let _ = for valid initializer, withholds for raw
  Result (would drop failure), copy update, guarded statement. SPEC
  explicitly says let _ = raw Result drops failure as data.
- Real XLD current main 9b7e453af5d6bd67caeac95f2844f2ce56d0f59d,
  src/dynamic/hash.xsh a1f2a72bd84a894d429740ede0cea303351816dd:
  pure fits(what:Str,value:Int)->Result[Int,failure.LinkError],
  checks numeric range then returns the unchanged valid Int. At lines
  54,105,106 caller only needs validation, uses let _ = fits(...)?
  so failure propagates and payload is intentionally unused. Source
  only, no linker code execution.

## Checker and runtime controls

1. Check the three exact submitted/accepted pairs as main.xsh with the
   exact svc.xsh module and XSH_MODULE_PATH private cwd, cache off.
   Expected submitted2, accepted0. Record actual diagnostic codes,
   spans and fix offsets/replacements.
   For the two originally exact one-insertion pairs compare prefix
   and suffix of preexisting accepted source to submitted slices
   at the emitted offset and verify inserted text; no repaired source
   generation, writing or checker/runtime of model-derived altered
   code. Third compare its existing accepted specific call line
   (not whole patch equivalence) and other diagnostics. No machine
   transformation applied to author files.
2. Eighteen fixed owned checker controls in assets/controls:

| Case | Expected |
| --- | --- |
| bare-success | check2 ignored non-Unit success, exact insertion fix |
| discard-success / discard-failure | check0 both; runtime exit0 publish/after vs exit3 publish only and checked error |
| raw-result | check2 ignored Result, no machine fix |
| raw-discard-failure | check0 runtime exit0 publish/after: failure discarded as data |
| unit-success / unit-failure | check0 both; implicit Result[Unit] statement propagation, success0 commit/after vs failure3 commit only |
| guarded-bare / guarded-block | check2 with no insertion / check0 print after, guard false skips effect |
| copy-update / copy-intentional-discard / copy-assign | checker2 no insertion / print length1 / print length2 |
| int-final | check0 final top-level Int is status7, not ignored |
| bool-statement | checker rejects boolean statement, separate diagnosis |
| plain-unit | check0 print note/after |
| builtin-marked / builtin-unpropagated / builtin-unmarked | checker-only test bodies, expect check0 / ignored Result2 / ignored non-Unit2; no test process execution |

Run only accepted hand-authored non-builtin control sources under
normal and forced frames, pinned actual release, private cwd,
cache off, timeout30. Compare exact stdout/stderr and exit, no host/file
operations from controls. The builtin cases contain script strings
solely for checker discrimination and never execute. For failure
cases runtime diagnostic must identify the specific error; record raw
output, not assume call traces.

Decision: if both exact one-edit accepted bytes match existing actual
checker replacement and positive controls propagate/discard as
specified, prefer current explicit syntax and use existing structured
diagnostics. Evaluate what guide burden can be removed only when safe;
do not drop failure handling, invent inferred discard or expose
user-defined discardable annotations on this evidence. Mark any truly
incorrect hint narrowly; do not report intended raw Result discard,
copy/guard protection or top-level status as bugs. If syntax invalid
record and stop affected control, no unregistered repair.

Budget 6 checker-only original author arms, 18 owned checker invocations,
at most 22 owned runtime arms (11×2), 30s each, five CPU minutes.
No author/consumer/service/test subprocess execution, model, sealed
input, compiler build, product/source or issue changes without approval.

## Results

Exact prereg 9883505a5fa0a880987f1a3b98e48355cba5cd70 pushed before
any check or runtime execution. On released4201 x86-64 Crabc, six
exposed checker-only arms and eighteen owned checker controls completed.
Ten accepted owned non-builtin sources actually executed under normal
and forced frames, **20 runtime arms**. No author program or service
execution, no checker fix application to author code, test subprocess,
real linker execution, live host operation, model, sealed task,
compiler build or product edit.

### Existing structured repair matches accepted bytes

All three original submitted files exit2, all three exact preexisting
accepted files exit0. All three historical ignored-result diagnostics
reproduced on this release. Other than the success payload discard,
only image-promote-3 has other errors (two duplicate-name, one
standard-module-shadow). The current structured fix is insertion of
eight bytes (let _ = followed by space; hex 6c6574205f203d20).

| Pair | Actual diagnostic line and offset | Prefix / insertion / suffix equal to preexisting accepted? | Existing accepted call line |
| --- | --- | --- | --- |
| luna-pre4-image-promote-2 | 54, 1488 | yes / yes / yes | 54 |
| luna-pre4-image-promote-3 | 67, 2056 | no / no / no (other edits) | 65 |
| luna-pre4-release-assets-1 | 56, 1565 | yes / yes / yes | 56 |

Offsets are actual byte offsets from original diagnostic, all
zero-width. Comparison checked the original prefix, existing accepted
insertion bytes and accepted suffix against original suffix at the
offset; no revised author source was assembled or written. For the
third, the actual existing accepted line matches the left/right
slices of the original offending line around the insertion; the
overall program is not a one-edit repair. Exact comparison TSV and
raw checker diagnostics are archived. These are actual deterministic
repair outputs that correspond to *already accepted source*, not a
fresh repair experiment, program execution, or new author success
measure. The pre5 aggregate remains a separate cohort, and its raw
individual programs were not available.

### Actual statement semantics

18/18 preregistered checker outcomes match. The bare-success fixture
produces check.ignored-result for a propagated Record payload with one
insertion. Raw Result statement rejects with no fix. Guarded bare
success rejects with no insertion; diagnostic explains binding or
explicit if block. Discarded list push emits a specific copy-update
diagnostic (returns a new list and leaves items unchanged) with no
insertion. Bool statement reports check.bool-statement (the distinct
assert suggestion); we did not apply it. Marked builtin test.expect
with ? checks as expected, without ? raw Result rejection; test.run_script
with ? rejects ignored success payload. Neither builtin fixture executes.

All 20 runtime arms on the ten accepted non-builtin sources have
identical normal/forced exit/status bytes; 14 exit0, four expected
exit3, two expected exit7. Empty stderr except the propagated typed
failure diagnostics.

| Control | Actual status / stdout, escaped newline |
| --- | --- |
| discard-success | 0 / publish\nafter\n |
| discard-failure | 3 / publish\n |
| raw-discard-failure | 0 / publish\nafter\n |
| unit-success | 0 / commit\nafter\n |
| unit-failure | 3 / commit\n |
| guarded-block | 0 / after\n |
| copy-intentional-discard | 0 / 1\n |
| copy-assign | 0 / 2\n |
| int-final | 7 / empty |
| plain-unit | 0 / note\nafter\n |

Propagated discard-failure produces actual Failure.Broken: not
published at 13:9–13:24 in both modes; unit-failure actual
Failure.Broken: not committed at 13:1–14:1, both actual status3.
Raw explicit discard suppresses the error intentionally as data and
continues, its stdout coincides with success:
dae104a9f25b18099571c35a80c9079550f29aea91b0d3ad8f9eea5d43aa2f33.
This is a meaningful contrast, not an alternative fix. Rewriting
all bare Result statements to silent discard would remove propagation
intent; rewriting unwrapped copy updates to discard would silently
lose intended updates. The final integer status7, guard side-effect
skip and separate Bool/assert behavior also distinguish statement
contracts. A bare successful payload with explicit ? currently
rejects before execution; no actual alternative grammar was executed,
so no claim about a prospective change's precise runtime.

The selected current XLD caller fits(...) uses the existing explicit
validation-discard idiom; preserving its failure propagation is
important. No real XLD code was run. The explicit signature-level
test.expect discardability is a real narrow exception intentionally
authored in the registry and validated by checker controls, not a
reason to make all Result payloads implicitly discardable.

## Decision

**No language or diagnostic change for this observed Luna cluster.**
The current structured fix already matches two exact independently
accepted one-edit counterparts and the third corresponding
call-line change. The existing rule/guide communicates intentional
discard, and the checker offers a deterministic source insertion
at the correct eligible location. Preserve explicit statement meaning:
Unit and Result[Unit] rules, apply propagation before intentionally
discarding another value, raw Result handling as data, copy-update,
guard and final exit-int boundaries. Do not broaden inferred discard
or expose a user-defined discardable-signature mechanism without an
actual stronger need. Exact checker repair is already available; the
evidence does not establish a need for an alternative syntax, and
removing this rule from the guide without broader real author evidence
is not justified. No new issue, grammar patch, repair applied or
production change. Await actual fresh Luna evidence in the exposed
authorized cohort before revisiting these closed author cases.

## Evidence and reproduction

[Assets](assets/lab62-value-discard/) include exact selection hashes,
all 18 owned sources, checker stdout/status, 20 runtime stdout/stderr
pairs, original raw SHA ledger (checker timing stderr hashes only),
and fix-comparison.tsv. Only disposable absolute paths and executable
path normalize to WORKDIR/PINNED_XSH labels in the archive; raw runtime
diagnostic bytes agreed before normalization. Prereg manifest unchanged.
Final SHA256SUMS digest
940b30b552d4dab01304ffb54262d09d2c825fa1278f013a4da284d96dbe6672
(90 entries; verified).

Verify pinned release binaries and selection. Copy each original
submitted/accepted to main.xsh and existing svc module to svc.xsh in
private cwd; run only xsht check --format json main.xsh, cache off,
XSH_MODULE_PATH private root, 30s bound. For the three emitted fixes,
check prefix/insert/suffix against the unchanged preexisting accepted
files at exact byte offset as described; no fixed source generation or
execution. For the owned controls run checker only on every file,
then execute the ten accepted non-builtin names from run-status.tsv
using xsh FILE under normal and XSH_INTERNAL_TEST_FORCE_FRAMES=1.
Never execute the builtin test scripts, author files or rejected
controls. Compare exact status/bytes, not timing.
