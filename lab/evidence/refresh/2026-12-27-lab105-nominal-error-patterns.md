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

Pending.
