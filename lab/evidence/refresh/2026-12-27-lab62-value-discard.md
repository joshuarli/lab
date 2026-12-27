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
