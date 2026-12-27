# LAB-105 registered nominal failure-pattern coverage

[Task](../../../docs/research/LAB-105-nominal-error-patterns.md),
[LAB-13](../../../docs/research/LAB-13-typed-failure-sets.md) P2/P4 and
[LAB-32](../../../docs/research/LAB-32-closed-failure-coverage.md). Research
only: no product or new compiler candidate. Registered before executing
any checker or runtime control/model. Source inspection selected real callers.

## Pins and real callsites

* XSH observed master 35e375a971999a07faafd7267932d69277ee4d91; exact blobs
  match the released 4201 controls: pattern.rs 1c46c7321f1f55831b9022f3c331d468e881162a,
  stmt.rs 3607c904deaf70884ef94c1ef72cbe6f85c6f866,
  types.rs a18f5dad1e95ac1545f9782cddd791e0767771f1,
  SPEC.md 87451d5087f31484f99752149397312b863c1f1e.
  Published release XSH 4201fdd5ccafb958839a81aa25558a671ed31d9c,
  xsh SHA256 67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d;
  xsht 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
  Actual runs on the release, not rebuilt master.
* Xsqlite 79433cc77e9df24cadca54796583e7631be46849. Source src/api/engine.xsh
  09bf84e25a289a832688910b4e8e57627dc5dd40 defines singleton
  StatementFailure at line1412, step returns typed Result at1463;
  src/rel/dml/conflict.xsh d70566792535a3d1b3f92d281ad1183b9cec020b
  singleton DmlFailure at34, run_insert/run_update at3036/3351.
  Engine outcomes lines1514/1538/1617/1880/1890 and
  src/api/file.xsh 9d17faddf69961c74f76952e458ae308c794bf10
  lines1118/1301/1353/1407/1493/1556/1655/1669/1690/1726/1774/1802;
  src/cli/main.xsh a693f3660df68b5e01952d4536b7f06a4499a130 line297.
  Existing exact nested branch captures connection/cause; no consumer
  execution and no claim of behavior changes. Real DbError has 20 variants
  (contracts/failure.xsh cdb85cf82f8ec51abdaa1d1af38ef3afcf316bbd);
  catch-all fallback in open_source/parse_statement is intentional.
* XLD c5e1364b0efd5db5d26d59e2f4a6115435abf0ae current shallow source.
  EncodeError contract 7d72178f70237195885b0ad6b70899a5f7fd02a2,
  vectors/arm64 test b88ba351cd1bc9ac42e99ada58160017f588404b /
  99974a2430c5c9253722a3da2b835cf3708e1f0b remain the LAB32 actual case:
  classify OutOfRange then fall back all others, future added variant risk.

Frozen lexical screen of tracked src/tests *.xsh: exact same Err binder
and immediate nested match of same variable, optional surrounding block;
record rows with exact commit/file/line and first arm. Separately count
same-line Result[...Union[ spellings. Not a parsed/typed inventory;
no multiline/alias union census or proof of automatically applicable sites.
The two singleton families are the selected concrete P2 payoff; do not
flatten arbitrary nested matches, especially a binder reused in fallback,
effectful branch sequencing or partial guards. No real P4 caller proven.

## Acceptance and predicted behavior

Existing checker (xsht check --format json, cache off) on frozen
fixtures/checks.json: all hand-authored, no source from model/corpus.
Treat listed primary code/status as expected, preserve actual diagnostic
spans, including unexpected results. Only runtime.xsh, after check success:
default and XSH_INTERNAL_TEST_FORCE_FRAMES=1, exact status0/stdout equal
runtime.expected/stderr empty. It compares actual nested same-family vs
already legal direct *statement* behavior, then explicit nested typed
union match; independent expected output. No execution of rejected
fixtures. Both module families named Fault and variants Shared but
different fields. Guard and facet preserve existing order, case 1 matches
specific guard before fallback. No capture inference or broad Error widening.

Candidate **model**, not checker: finite-set coverage can count an unguarded
Err variant only when the payload is already checked/irrefutable in a
known closed family and its canonical resolved family+variant belongs to
the actual static error domain. Known family facets retain existing
semantics; open Error/Any, record payload refinements, guards, unresolved
identity, invalid fields or literal payloads cannot establish coverage.
Ok remains independently required. Explicit catchall remains allowed.
Conservative proof may fail to prove some genuinely exhaustive combinations.
Closed union extension must distinguish canonical module identity and
error family name, not spelling, preserve branch capture types and reject
foreign family/no ambiguous inferred .Name. No generic union/facet change
or acceptance of statement coverage gaps: statement policy unchanged.
Use coverage_model.py to check fifteen fixed examples, finite subset
soundness (all possible guard booleans), ordered-arm partition, and
mutants flattening identities, ignoring guards and payload. This is
independent semantic abstraction only, not proof on compiler AST,
arbitrary XSH types or product.

Decision thresholds: recommend **P2 focused RFC** only if current
real one-family caller burden and the actual workaround/negative
comparisons reproduce, with model no false positives and all mutants
detected. P4 independently held absent actual closed Union caller need,
and until actual canonical identity, field/type/spans, runtime matching,
full checker and verifier qualification. No statement exhaustiveness
change, no generic pattern solver. If new checked behavior contradictory,
record exact block. Guide delta count exact rules removed/added, including
any existing incorrect statement on typed Err binders; no publication
or throughput claim. Do not correct invalid synthetic syntax without
preserving receipt and prospectively registering exact mechanical edit.

## Prospective mechanical correction

First run following exact prereg 506cc600f4be508285326de9e899876e31ed99ab:
all 24 checker invocations had four independent missing module/public
documentation diagnostics in the two owned modules. Original fixtures,
check summary/stdout/stderr retained. The non-module diagnostics match
the preregistered expected codes, and positive cases have no other
diagnostics; the runtime check did not qualify, so no runtime executed.
The independent model executed and passed 15 fixed examples, 6144 subset
checks, 10080 order controls and all three mutants. No rerun of model.

Before any recheck, add exactly two comment lines (module and public
declaration doc with separating blank) to alpha.xsh and beta.xsh in
corrected-fixtures; all other fixture and oracle bytes identical. No
semantic or acceptance change. Verify source transformations, repeat
24 checks and run the same single owned runtime program only if check
succeeds. Preserve original diagnostics and results.

## Results

Correction commit c6d42e4e40dce2e32c998c67fdeb9f6f007c389d added only module
documentation. The 24 corrected invocations match every preregistered
status/required code. There are five status0 checks, nineteen status2
checks. The independent receipt verifier asserts byte-preserved fixture
contents and identical *entire* parsed diagnostic records before/after
excluding exactly the four module comments diagnostics per input (not
just code counts); all main-source spans are unchanged. The intermediate
summary's separate incidental empty-stderr check is false for five
successful checks because xsht emits its normal stage summary to stderr,
not a diagnostic. The frozen acceptance was status and required code;
all five have empty stdout and only that summary. No rerun or alteration
of raw records.

| Actual current checker over owned fixture | Status and observation |
| --- | --- |
| P2 complete, guard, literal, missing variant, facet, whole-record binding, record partial and alias | 2: same `check.match-value-exhaustive` missing `Err`, subject 22:9–22:10. Even fully covered variants do not compose under Err. |
| P2 missing Ok | 2: missing `Ok, Err`. |
| P2 foreign family with same variant spelling | 2: `check.pattern-type` at 24:9–24:32 plus missing Err. |
| P2 explicit residual Err binder / existing nested | 0: no diagnostics. |
| P4 complete / duplicate sibling / missing family / missing variant | 2: each qualified variant on Union gets `check.pattern-type` at its actual pattern span, plus missing Err. |
| P4 open Error | 2: family patterns admissible but still missing Err, no finite family coverage. |
| P4 bad field | 2: independent `check.pattern-field` at 26:25–26:29 as well as type and coverage errors. |
| P4 inferred .Shared | 2: `check.inferred-variant` at 24:9–24:23 explicitly names canonical Union[alpha.Fault, beta.Fault]. No arbitrary choice. |
| P4 foreign | 2: `check.pattern-type` at 27:9–27:20. |
| P4 existing typed family nesting | 0: no diagnostics. |
| P2 partial statement / P4 union statement | 0 / 2 respectively. Statement coverage not tightened. |
| Runtime check | 0, no diagnostics. |

Default and forced-frame interpretation of corrected runtime.xsh both
status0, empty stderr, exact independent six-line golden stdout SHA256
24674d1c0cf3274a062e534964fe5874c47cc1cc73a8e6d909c274744e7e498f:

```text
shared:0|a:0
special:1|a:1
missing|a:gone
ok:3|b:bee
ok:4|b:busy
ok:5|ok:5
```

This exercises existing nested value and already-supported direct
statement behavior in one family; it does **not** execute a currently
rejected direct value form or direct Union form. Alias namespace a/b
resolves two distinct module families of the same nominal spelling and
their Shared variants have different typed payloads. Actual nested case
returns the intended field for each, guard order selects 1 before the
fallback, facet retains missing case. Actual checker accepted a whole
error alias capture in the otherwise rejected P2 direct arm, verifying
type and coverage are distinct. The finite independent abstraction
passed all fifteen fixed cases, 6144 subset soundness conditions
(including both guard valuations within accepted subsets), 10080
first-arm order comparisons and three mutants. These are finite model
case counts, not XSH compiler tests or proof of arbitrary pattern syntax.

### Actual source and narrowing the proposed rule

In current stmt.rs lines2404–2568 VariantCoverage records
error_variants by Name (no family key; covers_error_variant tests
the unqualified variant Name), collect_variant_coverage counts a
Result constructor only when its argument is already irrefutable;
lines2608–2683 Result requires both names while Union admits
typed member-test coverage. Current pattern.rs lines1116–1124
rejects ErrorVariant on Union, allowing exact canonical ErrorFamily
or ErrorVariant, broad Error/Any/Unknown/ProcessError. Existing single
family checker identity guard is load-bearing if coverage records bare
names. XSH SPEC §6.8 explicitly exempts Result subjects from statement
exhaustiveness and requires value exhaustiveness; no contradiction
with current result.

**P2 focused source design (recommend RFC only):** change the value
coverage proof, not runtime desugaring or grammar. For statically
resolved Result[T,F] where F is one visible closed declared nominal
family, take only already checked unguarded Err payload patterns,
resolve their actual family identity and account for covered variant
payloads using the existing single-family sufficient rule, recursively
through existing transparently checked group/alias/alternation only.
Require irrefutable Ok coverage independently, or existing catchall
on whole result. Count a whole-family or wildcard Err as before.
Reject unknown/recovery, foreign or ill-typed patterns even if their
names coincide, guards, literal or record-shape refinements, and do
not allow finite subsets to discharge broad Error/Any. Existing facet
coverage may count only verified facets of the exact declared family;
no new facet or inferred variant resolution. No narrowing of Result
statement semantics, cleanup semantics, ordinary errors or catches.
No evaluation reordering or duplicate subject evaluation: execute
the exact existing pattern AST and ordering. Exhaustiveness diagnostics
should report uncovered nominal variant names (qualified as necessary)
and independently missing Ok, preserving original subject/field/use
spans, and not introduce a broad solver. A real candidate needs
complete current checker conformance and Full verifier/runtime parity
in both routes and exact real caller gates, not just this model.

**P4 independently held:** before accepting explicit qualified
variant patterns on closed nominal unions, derive checked canonical
(family identity, variant identity) metadata from actual name resolution,
not alias spelling or raw Name. Ensure unique concrete member, variant
and payload typing, reject absent families and ambiguous inferred
variant, count only full payload matches and track membership by family.
If union coverage also needs revision, preserve existing whole-member
type tests, false/guarded/partial control and direct statement union
exhaustiveness policy. The model's bare-name mutant incorrectly
covers beta.Shared from alpha.Shared, proving simple union-guard
relaxation without canonical coverage is unsafe. No production P4
caller was established by the frozen source screen; no implementation
or independent RFC recommendation until such use exists and actual
checker/runtime/verifier controls qualify. No broad union inference.

### Fleet and guide economics

Exact source lexical census:

| Current repository | src/test XSH files | direct Err binder→same-variable match | first arm selected singleton family | same-line Result...Union |
| --- | ---: | ---: | ---: | ---: |
| Xsqlite 79433cc | 76 / 85 | 43 / 37 | 18 / 22 | 0 / 0 |
| XLD c5e1364 | 123 / 96 | 0 / 0 | 0 / 0 | 0 / 0 |

The 40 first-arm matches are a candidate **surface count**, not verified
rewrites; 18 production source positions and 22 test positions. Three
specific value-tail examples in current Xsqlite reviewed source only:
`cli/main.xsh:297–299`, `api/engine.xsh:1890–1892`,
`api/file.xsh:1301–1303`. Each 3-line single-arm inner match can become
one existing syntactic outer arm once the proposed P2 proof is accepted,
e.g. `Err(StatementFailure.Failed {connection: _, cause: cause}) => Err(cause)`.
That removes two nesting lines per each of these three sites and one
intermediate named binder, leaves each branch result and retained
connection flow unchanged by construction. No claim for the other
37 shapes without typed whole-caller review; no rewrite or actual fleet
test execution. The XLD prior actual fallback hazard is another
maintainability witness already addressed by nested exact family
matching, not a verified existing production failure. No same-line
union signatures found; multiline/aliases may be missed.

Current docs/agent-context.md blob d1cfffbb73e1e5343802a0fd806732868613efc8
lines83–91 explicitly say always end the match in else or Err(e), and
Err(e) binds Error never the family. The latter is too broad for the
declared closed Results (existing P2 nested and P4 typed matches
already pass, no residual Error needed). Recommend **correct the guide
independently** to say: Err(e) binds the declared failure type; for
broad Error retain the fallback; current known family can be covered
by a nested exhaustive match. If P2 is later implemented, replace
the blanket residual requirement with one existing general value-match
coverage rule: complete unguarded known nominal variants (and Ok)
suffice, otherwise retain a residual. No additional token or grammar
rule, one nested workaround instruction removed for proven closed
case, one condition added to existing coverage rule; other guard,
open Error, qualification and alias rules remain. No guide text
changed here, no author throughput or general cognitive gain measured.

## Disposition

Advance P2 to a small separately owner-approved source RFC with real
candidate qualification, not production merge. Preserve existing
nested idiom now. Hold P4 for actual demand and canonical resolution
implementation; reject bare-name relaxation, no statement coverage
or inference changes. Independent model is bounded soundness evidence,
not verified checker/runtime implementation. All results, source pins,
fixture/original/corrected bytes and receipt verifier are archived.
