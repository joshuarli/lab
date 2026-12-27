# LAB-32 preregistration: closed nominal failures, not broader Error inference

Registered before checker execution; source inspection only precedes design.
[Task](../../../docs/research/LAB-32-closed-failure-coverage.md),
[LAB-13](../../../docs/research/LAB-13-typed-failure-sets.md) prior.
Check-only exposed differential: no candidate compiler, program execution,
model calls, sealed tasks, production change or speed claim.

## Hypothesis and disproof
A closed failure type provides most needed coverage already through an
explicit Err binder followed by the existing exhaustive family match.
This can prevent future variants being classified through an overly broad
fallback in actual XLD tests, and explicit capture annotations preserve
declared closed Error unions where intended. The documented direct
nested Err spelling is expected to be conservatively rejected, but its
lack of ergonomics alone is not evidence for broad inference or statement
policy change. If an existing explicit/nested form cannot preserve the
verified type, if narrow annotation incorrectly accepts a foreign/open/
cleanup source, or if different nominal variants count as exhaustive,
record the actual checker defect, hold any implementation and preserve
original output. No change from a bare rejected diagnostic alone.

## Exact inspected inputs
- Published Crabc Linux x86-64 xsht
  4201fdd5ccafb958839a81aa25558a671ed31d9c SHA-256
  07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
  Current inspected XSH master 3aa4dcb9692136f1fd0b3797653a0c4a6fd69639.
  Both have identical Git blobs: src/sema/check/pattern.rs
  1c46c7321f1f55831b9022f3c331d468e881162a,
  stmt.rs 3607c904deaf70884ef94c1ef72cbe6f85c6f866,
  types.rs a18f5dad1e95ac1545f9782cddd791e0767771f1,
  callable_application.rs a3a1011ec567f0eeff6bdd8c660ac832760f2fe2,
  wrapper_operation.rs 2437b2c5853e393ca53a44e96b1723ea20880951,
  SPEC.md 87451d5087f31484f99752149397312b863c1f1e,
  formal/Xsh/Results/OrdinaryJoins.lean c04530ed5025c1cccec9f4ce7f86601eb790dd76.
  Actual checks use release, not newly built master. Existing Result
  coverage requires irrefutable Ok/Err, while direct family coverage
  enumerates visible nominal variants; partial payloads do not compose.
  Capture checks contributions against explicit expected type; otherwise
  join_error_types preserves same family and widens unlike ones to Error.
  SPEC §8.8 excludes runtime faults, exit and cancellation from ordinary
  capture, and preserves nested Result tail.
- Current XLD main 9b7e453af5d6bd67caeac95f2844f2ce56d0f59d.
  Retained pinned source a18d27b6dd885f487a7a7d65623753e9f6183bae
  for actual source copies (not current full product). All selected
  source blobs byte-match current master:
  [contracts/relocation.xsh](https://github.com/laputa-systems/xld/blob/9b7e453af5d6bd67caeac95f2844f2ce56d0f59d/src/contracts/relocation.xsh#L8)
  7d72178f70237195885b0ad6b70899a5f7fd02a2
  (two EncodeError variants);
  [reloc/apply.xsh](https://github.com/laputa-systems/xld/blob/9b7e453af5d6bd67caeac95f2844f2ce56d0f59d/src/reloc/apply.xsh#L387-L400)
  e7d3664f5754d6b91875f8f30c489e444254f6fa
  (typed result at lines36–60, sequence rewrite149–158, diagnostic387–400);
  src/reloc/tls.xsh 0046981d321034fc93d4613dacf36600a2b03a2b
  (same OutOfRange name, distinct Rejected family);
  src/reloc/arm64.xsh ef6e9b8d49ca5b114ded78388b062a80d7348945
  (typed encode);
  [tests/reloc/vectors.xsh](https://github.com/laputa-systems/xld/blob/9b7e453af5d6bd67caeac95f2844f2ce56d0f59d/tests/reloc/vectors.xsh#L14-L21)
  b88ba351cd1bc9ac42e99ada58160017f588404b;
  [tests/reloc/arm64_test.xsh](https://github.com/laputa-systems/xld/blob/9b7e453af5d6bd67caeac95f2844f2ce56d0f59d/tests/reloc/arm64_test.xsh#L13-L20)
  99974a2430c5c9253722a3da2b835cf3708e1f0b;
  src/io/files.xsh 7c785cdb26ce3f984fd84479ecdd7cdb2a03c7cb
  (actual open host capture patterns, source inspection only).
  Retained source+tests deterministic ascending SHA-256 manifest of 260
  files has digest 6a7631b81629d801e3b219f92b4a62f7e38776d74c85e1c69646e159b298ece6;
  xsht-config.ini 7328fc2a671d9be15a5da50f60eaf54c811da9e8e8d8bfab8c642b09e4ef2666.
- Exposed Lab mistake corpus 79427bfab879b54937efbb521134685a9422f2bd;
  cases.json SHA 5085e00f8ba4695549cd76147ccc6f1409b1d0976e8410a0e635c509bd07e7b8;
  prior release-f0c70648.jsonl
  3099c9bc3b936558fd0427b1c84aac7f11a173f7a55d08401dc716214ad59778.
  Preselect four historical sole match-value-exhaustive diagnostics
  specific to nominal ServiceError covering open Error contracts.
  Check each exact submitted and accepted with its original svc module,
  copied as svc.xsh, following existing checker-only replay. No model
  program or service itself is run. Pair and module SHA-256
  (submitted, accepted, module):

  | Case / module | Digests |
  | --- | --- |
  | ember-pre-quota-alerts-1 / pre-quota-alerts | f080c66870cd638ffa1a60c1e23dd93f45be91f997503744e5bfdf45a0fdccc3; 4e68b3be3436c6e3f5c47b5de97066d7cd5c84862aa79e9e2c596db637c635f0; 0a985a3ebdd9a311e89a125ab74318e7ab9a34540f7ff27e8d5e9cba69f81e55 |
  | glimmer-pre2-lease-renew-4 / pre2-lease-renew | b7ef12a5400aeec68161752b5660d8749df7cb24c861cff653f9668550be52c3; 51afea12cdb40120c12060684c060e962282a24a9290cb203635449f9c0f5ffa; 49763b2969ea35fb7e3f6ff9c087eef23e8d5a9eecc5fb3f2364f4b9beaea67f |
  | glimmer-pre2-price-cas-4 / pre2-price-cas | 9c67314d001cd94f6ab9e6b5a328db6f22a45c0fb0994b6385c11bf5fd463397; dc2dacbda04f534356d4eb6a03c19d10fc362a3d0e46411410aa898f4744a368; 678e26a1afae0cce1a934ea11a192c9fbc4538dea15fd001b6fed877f2f65e22 |
  | glimmer-pre3-chunk-upload-1 / pre3-chunk-upload | cca2137970661c2da345de6d181fb44cebd8ff5643e0364f6ffa1274839b9311; 47faff76a3fef7382accf42bbf71beb2cbc8ebb2e67e5315700f732e79da43b3; 63b10e2cc782bc2bbbc088f37ebd2d7d138ba94a0cc78c2e47f32af3e76e9611 |

## Check-only method and hard controls
Use XSH_PREPARED_CACHE=off xsht check --format json FILE, status,
diagnostic codes/messages/spans (text supplemental only if needed).
No accepted program is run; checker success is not correctness judgment.

1. For two exact XLD test helpers with catchall misaligned, baseline check
   should succeed. Compare only single Err fallback changed to explicit
   Err(relocation.EncodeError.Misaligned {..}) (documented shallow
   coverage rejection expected), and legal existing form binding
   Err(problem), then match both family variants (expected accepted).
   Separate hypothetical copy of relocation.xsh adds one fieldless
   nominal variant, without changing producers. Original fallback should
   still accept; exhaustive nested family rewrite should reject missing
   variant. Also compare actual apply.xsh nested diagnostic else with
   explicit Misaligned branch and hypothetical future variant. This is
   a source-maintenance witness, not a reported incorrect deployed XLD
   outcome; no link/test execution or changed product worktree.
2. Synthetic matrix grounded in two distinct nominal families sharing
   OutOfRange, plus foreign family. Same-family declared and inferred
   try/capture retain exact proper error domain; explicit union typed
   capture and explicit function propagation should accept both.
   Mixed inferred broad Error assigning to declared narrow union should
   reject; keep documented join. Nested unpropagated Result tail
   should not silently flatten. Narrow annotated capture must reject
   broad source, assertion, foreign error or cleanup contributing
   another family; explicit appropriate union/error annotation
   is valid control. Check only, not runtime cancellation/cleanup parity.
3. Synthetic value matches: exact family direct folded Err arms
   conservatively fail; nested Err binder + exhaustive family accepts.
   Omitted variant, false guard, literal-field discrimination and wrong
   nominal family reject even if names coincide. Known complete union's
   nested member type tests should accept; omitted family and direct
   qualified variants on Union currently reject (P4 boundary, do not
   expand scope). Open Error with all known nominal family names still
   needs residual. Keep statement policy, general inference and effects
   unchanged. No general nested success-payload handling proposal.
4. Four exposed fixed pairs: collect exact current submitted/accepted
   results and diagnostics, compare existing repair syntax and actual svc
   signatures. A checker-accepted submitted program is NOT judged here;
   no execution. Determine whether a closed-family-only proof could
   legitimately help these open callers. Never narrow a service or
   silently insert swallowing error arm just to improve counts.

## Budget and decision
Five CPU minutes focused checker tests, up to 40 synthetic/fleet/exposed
checks plus bounded one replay, 30s per check; no model, author, consumer,
service or native execution, compiler build, new dependency or product
patch. Stop on unavailable source/pin or invalid unrelated control and
record actual outcome. Repair only fixture syntax, transparently; don't
alter expected acceptance or pretend invalid input was a valid negative.

If existing exact annotations and nested matching provide future-variant
coverage at real sites, prefer the current form, not a language change for
fewer lines. If exact family value match remains rejected only for
documented direct spelling, retain a **held** minimal compositional proof
sketch (single known visible nominal ErrorFamily, unguarded exact payloads,
unchanged Ok, foreign/partial/guard/open Error refused), no implemented
qualification. Reject wider inference and direct Union decomposition
without independent evidence. Actual false acceptance or unexpected
narrow rejection is concrete checker issue candidate with exact source
and result, hold all changes. If real callers/exposed controls unavailable,
defer/inconclusive. No new syntax or speed claim.

## Supplemental registration (after original checks, before these three)

Original typed-union capture and cleanup-union controls unexpectedly fail
with `compact.indexed-build` rather than normal checker type diagnostics.
Existing ordinary explicit propagation still succeeds. Three extra
check-only probes isolate the failure from auxiliary definitions,
explicit local annotations, and cleanup. Exact inputs under
[assets](assets/lab32-closed-failure/supplement/):

- minimal-union: two unrelated nominal contributors in a direct
  return-context typed try. Language expected exit0; specific verifier
  defect predicts exit2 with the observed exact message.
- minimal-single: exactly one contributing nominal family in the same
  explicit union (both calls return Second). Expected exit0.
- minimal-broad: same two unrelated contributors with explicit open Error.
  Expected exit0.

Same released xsht, cache off, 30s each, maximum three additional checks,
no execution or product change. Stop if minimal fixture gives unrelated
diagnostic; do not count it as confirming the defect.

The three initial supplemental checks rejected the fieldless constructors
`First.A` and `Second.B` as uncalled error constructors. Those checks are
invalid as the experimental control (recorded, not hidden). Before the
only permitted replay, change exactly those calls to `First.A()` and
`Second.B()` in the corrected copies. No expected status, contributor
set, or other source change.

## Results and disposition

Actual exact published 4201 x86-64 Crabc xsht, release binary hash as
registered. **40 original check-only arms**, plus three explicitly
registered supplemental arms with an invalid first attempt and one
constructor-only replay (6 further invocations). No program or service
execution, candidate compiler, performance or author-throughput claim.
No model calls and no source change in XSH or XLD.

### Actual XLD: existing nesting already gives closed coverage

All 14 preregistered checks agree with the prediction.

| Arm | Checks | Status |
| --- | ---: | --- |
| Unmodified relocation vectors, ARM test, production diagnostic | 3 | 0 each |
| Direct change to two explicit nested Err constructors | 2 | 2 each, missing Err |
| Explicit inner family match (including production diagnostic alternative) | 3 | 0 each |
| Hypothetical additional variant, unmodified catchalls | 3 | 0 each |
| Hypothetical additional variant, explicit inner matches | 3 | 2 each, missing Future |

The actual test helpers map every non-OutOfRange error to misaligned,
while the declared EncodeError has Misaligned as the only other variant.
The hypothetical addition is not a reported incorrect deployed result.
Existing nesting can keep tests honest about future variants today.
The production default diagnostic may be a deliberate residual policy:
do not change it without the receiving owner's intent. No language change
is necessary just to achieve closed-case matching.

Direct `Err(Family.Variant {..})` arms do not provide compositional
coverage of the outer Err under the current documented rule. A future
proof for a single known visible nominal ErrorFamily would need exact
unguarded whole-payload coverage, unchanged outer Ok coverage, no foreign
or partial field matches, and preserved open Error rejection. No
implementation is justified by the current ergonomic difference alone.

### Synthetic checks: explicit capture exposes a separate verifier defect

16/18 original controls agree with expected status. Inferred same-family
capture, nested Result tail and exhaustive known-union nested type tests
accept. Every preregistered narrow/foreign/assertion/cleanup and missing,
guarded, literal/partial, open/union-direct negative rejects.

Unexpected: `mixed-explicit` and `cleanup-union` (both expected legal)
reject at the indexed Full verification stage, not with the ordinary
type checker rejection:

    compact.indexed-build
    indexed IR could not encode full_ir_verification:
    captured error producer disagrees with its nominal error contract

The additional minimal controls first rejected all three because zero-field
error constructors had been written without parentheses (invalid fixture
run; exact inputs and diagnostics preserved). The sole permitted replay,
with only the constructor spellings corrected, confirmed:

| Control | Expected language status | Actual |
| --- | ---: | ---: |
| two unrelated nominal contributors, annotated union | 0 | 2, same Full error |
| same nominal contributor twice, same annotated union | 0 | 0 |
| two unrelated nominal contributors, explicit open Error | 0 | 0 |

Ordinary explicit ? function propagation remains accepted in the original
same-source positive controls. The failure is therefore not the ability
to declare an error union. Exact current master
`3aa4dcb9692136f1fd0b3797653a0c4a6fd69639`
has the identical Git blob
`5220800fd3ff9ac405669e21b84d26eee919a238` for
`src/runtime/eval/indexed/full/verify_schemes/producers.rs` as release4201.
At line 8075, Capture compares the join produced by
`join_captured_errors` (8831) against the requested error contract.
`Type::captured_error_type` in sema/types.rs:885 deliberately infers
open Error for unrelated nominal contributors. The checker
`end_error_boundary` in sema/check/types.rs:271 instead validates each
contribution against an explicit expected contract independently.
This mismatch accounts for the exact observed rejection; the provenance
walk and the verification budget are not dispensable. A narrow source
direction is per-contributor validation of the independently derived
contracts when checking a declared capture, preserving all charging,
structural and provenance checks. This is not a qualified patch:
retain current Full and the current inferred join, require adversarial
prepared-IR rejection and actual normal/forced/native typed failure and
cleanup parity. Similar Retry source logic is not evidence of a Retry
defect; no Retry experiment was registered or run.

Filed one minimal unclaimed [XSH #1714](https://github.com/laputa-systems/xsh/issues/1714)
after three duplicate issue/PR searches returned zero. No production
change or automatic inference expansion.

### Exposed corpus: open service contracts still need open coverage

Four fixed accepted/submitted pairs reproduce the historical boundary:
four accepted checker exit0, four submitted exit2. The submitted
diagnostics are all `check.match-value-exhaustive`, with five reports
across the four files (chunk-upload has two sites on this exact release).
Every relevant source svc signature declares `Result[..., Error]`;
specific ServiceError names cannot prove that open domain exhausted.
A proposed closed-family-only proof cannot legitimately admit these
submissions. No program was executed, so acceptance here is strictly
checker status, not correctness or model success.

### Reproduction and evidence

[Assets](assets/lab32-closed-failure/) contain exact hand-written
synthetic sources, both supplemental attempts, portable relative XLD
patches, all status TSVs and all diagnostic stdout. Only the disposable
absolute work directory prefix was normalized to `<WORKDIR>`; other
diagnostic bytes are retained. The original artifact SHA-256 manifest
includes raw stdout, stderr (which contains nondeterministic stage
times), local patch bytes and status rows. Archive SHA256SUMS digest:
`0afe9b254854ffddb0ad8312d5a4348a54aa26898daa3f57644329ea1ea3f82e`
(82 entries). All corpus input and selected XLD source digests in the
registration matched.

Replay by verifying the registered xsht checksum. In a private workdir
run `XSH_PREPARED_CACHE=off xsht check --format json FILE` (30s maximum)
for each `synthetic/*.xsh` (not the common.inc textual source), using
the exact filenames and the status TSV. Repeat in the supplemental
directories using the three files in each, including the invalid initial
constructor control only if reproducing that historical mistake.
For XLD, verify the 260-input manifest at the registered source, copy
`src`, `tests` and `xsht-config.ini` into private directories,
one original and one per patch. Apply the relative patch only to each
fresh copy (strip one leading path component); checker-only examine the
absolute paths enumerated in fleet-status.tsv from the corresponding
copy's root. For each corpus pair copy the registered submitted or
accepted .txt verbatim to main.xsh and registered module to svc.xsh
in its own directory; run checker from that directory with
`XSH_MODULE_PATH` equal to that directory, cache off. Compare status and
diagnostics, not timing. Never execute the model-authored programs.

**Decision:** prefer existing explicit nested match for closed-family
caller coverage, reject a broad language-widening change. Advance the
specific explicit typed capture failure into ordinary XSH issue triage,
but keep any compiler implementation held until independently qualified.
Keep open service contracts broad. No speed or higher autonomous author
throughput was shown.
