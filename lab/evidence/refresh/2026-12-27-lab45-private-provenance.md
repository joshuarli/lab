# LAB-45 preregistration: private nominal name is not automatically opaque provenance

[Task](../../../docs/research/LAB-45-private-provenance.md), prior
[LAB43](2026-12-27-lab43-typed-html.md). Freeze exact fixture modules
and sources before any checker or runtime execution.

## Hypothesis and scope

A private nominal schema might block ordinary accidental construction
while still escaping through exported factory return, structural alias,
contextual Any.require, mutable field or dynamic callable. XSH explicitly
says nominal identity is not present at runtime; dynamic callable checks
nominal parameters by record fields. Test real private name resolution
separately from actual content provenance. Built-in validated RelPath
has a property check and is a meaningful contrast, not interchangeable
with user-named record shape. No compiler patch, new package or live
filesystem operation, no browser or insertion of synthetic markup into
a real document. If safe direct serialization of raw input already
suffices, prefer that simple solution. Do not report a documented shape
conversion/dynamic call as a bug.

## Current source and real fleet witnesses

- Lab base `952763d7c3fa9ca06e7a95b176cc7938cfbd2de7`.
  Current XSH master `75b973873fea4edfd4eb70dc80312e488b6de7d9`.
  Exact published XSH4201
  `4201fdd5ccafb958839a81aa25558a671ed31d9c`, x86-64 Crabc xsh SHA
  `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`,
  xsht SHA `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`.
  Spec Git blob `87451d5087f31484f99752149397312b863c1f1e`;
  current and release match, sections 3.3 (private exports), 4.7
  (nominal: constructor and require, structural reads/spread, dynamic
  calls field-only), 4.13 (validated property).
  Exact current/release test blobs nominal-types
  `fbf416fe49fc3680effdb98f27c9493c1d10c4c1`, checker-modules
  `7b85fab43e91a9fe7ff01cd1a6b816d19b6a09d3`,
  schema-validation-boundaries `ee581ecd292cc825e98d6e5fc7684a9de72d1d42`
  establish exported identity, private type lookup rejection, declaring
  private schema via public wrapper, and explicit dynamic nominal field
  checks. Current and release src/sema/validated.rs both blob
  `b80e32e4678ee239befa0db8571ba74024cbcb7c` distinguish
  nominal record identity from RelPath native lexical property.
- Real XTS current main `da7241273b4f8fc5f8f86f0f6dad70dd20646851`,
  src/core/model.xsh blob `d848da549ea78d121abc427d50936f190bada948`
  exports nominal FileId, NodeId, SymbolId and TypeId; structural
  Source/Diagnostic/Binding contain those identities. These are useful
  static distinctions, not authority or proof of index validity.
  No XTS source execution.
- Real usr current main `0b76e9fdc450376f1f9c1d41ab8eb5242b417c55`.
  tools/sync/sync_xsh_lock.xsh blob
  `a322d94eba5f00fb8387790d1c9022c5cb0c32a3` creates FsRoot
  via open_root and validates lock basename as RelPath before atomic
  write. tools/workflow-lint/src/action_lock.xsh blob
  `3bb1d16d6bb0f04b586eb6052e26b1c075808a45` takes relative:RelPath,
  opens an FsRoot with lexical scope, reads regular bounded input. These
  use genuine validated lexical paths and handle-bound authority;
  no callsite edits, no filesystem operations exercised by our controls.

## Exact designed controls

Two hand-authored modules: shield.xsh keeps nominal Hidden private,
exporting make (always escapes), render (trusts claimed category), and
render_raw (escapes at boundary). Separate aliasbox.xsh deliberately
exports alias Exposed and a wrapper Box that contains private Hidden.
All outputs are only inert stdout bytes under isolated scratch. Check
17 fixed controls using published xsht cache off with private module
path. Run only accepted handwritten sources normal+forced with
XSH_INTERNAL_TEST_FORCE_FRAMES=1, 30s bound.

| Control | Expected or discriminating result |
| --- | --- |
| private-valid | check0, both import aliases preserve inferred identity, escaped output twice and field readable |
| private-ctor/private-require/private-name | check2, inaccessible private name or constructor |
| raw-record/spread/same-shape-local | check2, structural result or nominal identity mismatch |
| mutable | discriminating: whether mutation of returned field is permitted without losing identity; reject or raw output distinguishes provenance |
| context-require | discriminating: whether implicit require destination can name the private type from call context; fail or shape-only conversion admits raw payload |
| dynamic-valid | check0, expected raw output from documented dynamic shape-based parameter validation |
| dynamic-malformed | check0, expected runtime error exit3; missing field must still reject |
| alias-require | discriminating: whether exported alias permits explicit shape conversion of hidden identity |
| alias-ctor | discriminating: whether exported type alias also exposes constructor route |
| nested-require | discriminating: whether public wrapper conversion reaches private nested shape |
| relpath-require | check0, good shows a/b and invalid path require reports Err (true) |
| relpath-dynamic-invalid | check0, invalid path must reject runtime (exit3), not admit lexical escape |
| raw-boundary | check0, both typed and dynamic raw input self-escaping outputs equal and safe for fixed text context |

Successful syntax and appropriate actual stdout/diagnostics are required,
not merely a checker-admitted route. For uncertain cases preserve actual
result with source explanation; no guessing. For the known positive
expected private-valid output:
`<span>&lt;x&gt;&amp;</span>\n<span>&lt;x&gt;&amp;</span>\n&lt;x&gt;&amp;\n`.
Dynamic nominal and any other successful laundering route should output
`<span><x></span>\n` if admitted. The safe raw boundary prints
`<span>&lt;x&gt;&amp;</span>\n` twice. These markups never leave the
private execution evidence and are not passed to a browser.

At most 17 checker invocations, 22 runtime arms (maximum possible 11
accepted controls × two routes), 5 CPU minutes total. No unregistered
fix, new test or alternate candidate. A malformed fixture is preserved
and affects only that comparison. No product compiler build, external
calls, author execution, live file/path operations or sealed data.
A private nominal type intended for ordinary static identity is not a
security boundary when documented dynamic checks validate shape only.
Consider genuinely property-checking construction/validation or local
raw-input sink escaping if an invariant is needed; no generalized
language mechanism absent demonstrated demand.

## Results

Exact prereg pushed `eba9d969d0ddc9f5799c84c1ad79750bebd3a457`
before all actual checks. Release4201 x86-64 Crabc; all 17 checker
invocations completed, 10 accepted and seven rejected; ran only the
ten accepted handwritten programs under both normal/forced routes:
**20 runtime arms**, identical paired status/stdout/stderr. Sixteen
exit0 and four expected exit3; no unrelated diagnostics, no fixture
repair, browser, child process, live host file operation, real consumer
or model-authored program execution, new compiler or product changes.

### Private name and static identity are useful

The private module exports its factory and serializer, retaining the
private type identity on the returned value. Both import aliases use the
same returned inferred value, and its field is readable. Check0 and
actual stdout exactly:

    <span>&lt;x&gt;&amp;</span>
    <span>&lt;x&gt;&amp;</span>
    &lt;x&gt;&amp;

SHA-256 `f6bedb9d876d1093c723dc4d19008e86d202e20d6215f40009f6355a458df697`.
In the seven negative controls, no runtime execution was attempted:

| Attempt | Checker result |
| --- | --- |
| Call hidden constructor as module member | 2, check.unknown-method |
| Explicit private type name in annotation | 2, check.unknown-type |
| Explicit private require target name | 2, check.unknown-type |
| Pass structural literal | 2, check.type-mismatch |
| Spread returned value with changed field then serialize | 2, check.type-mismatch |
| Pass separate local nominal sharing field shape | 2, check.type-mismatch |
| Directly mutate escaped field on factory-returned var | 2, check.assign-target: field assignment requires a record value |

This is meaningful protection against ordinary accidental wrong-category
calls and straightforward mutation or reconstruction. It does not prove
content safety across all invocation forms.

### Five actual shape-based escape routes

Each of the following independently checks successfully and prints raw
`<span><x></span>\n` in both normal and forced modes, SHA
`f0bf284b6450fba38d1e1e15ef5fd0806568a5df03c132ef528d79fb44d03aa9`,
empty stderr. These outputs are inert private test evidence only.

| Route | Minimal actual mechanism |
| --- | --- |
| Contextual require, no public type name | `shield.render(raw.require()?)`; expected argument supplies private nominal target |
| Dynamic callable | `handle.call(argument)` with correct structural fields, private parameter type checked by shape |
| Public alias constructor | Separate module intentionally exports Exposed alias of Hidden; caller invokes aliasbox.Exposed(encoded: raw) |
| Public alias explicit require | Any record converted via require(aliasbox.Exposed) |
| Public wrapper nested require | Any outer record converted via require(aliasbox.Box), nested private shape reached |

The first two are present even though the shield module exports no type
name or alias. The last three depend on the separate aliasbox module
intentionally exposing the alias or wrapper: they are not a claim about
the entirely private shield namespace.

Dynamic malformed record is still rejected: check0, runtime exit3
both routes, empty stdout, actual
`type-error: lowered call expected Hidden, found Record` at 3:3–3:24.
The checker is not bypassing shape validation. It has no content
provenance in this nominal record. This is consistent with SPEC 4.7:
nominal identity is static, .require builds from fields, dynamic
calls hold the parameter to its record shape. The contextual expected
type makes naming privacy insufficient; it does not invent a new
run-time identity. The current declared rules, not an exploit or
compiler bug, explain these observations.

### Property-checking validation is different

The genuine RelPath control is intentionally pure and lexical: it
constructs Path values from a literal, does not access any files or
directories. Explicit good require permits a/b, bad ../x require
returns Err. Both runs stdout `a/b\ntrue\n`, SHA
`3f2c6c4428c3a5a698b5458e746c08d314c79e4443cd6a4292fed117d94faa60`.
Dynamic Pure.call with an invalid Path type checks then rejects
at runtime exit3 with the exact `type-error: lowered call expected
RelPath, found Path`, at 3:3–3:24; no stdout. Both diagnostic pairs
matched exact raw bytes. This agrees with the real usr callsites'
choice of RelPath validation before capability-relative operations.
It establishes lexical validation for this one valid/invalid pair and
dynamic boundary, not traversal, symlink, FsRoot lifetime or OS authority.

The real XTS public nominal ids are appropriate for preventing ordinary
static category mixups. They do not, by virtue of nominal identity,
prove that a particular index belongs to a genuine current arena or
generation. We did not test or judge XTS runtime index validation.

### Existing raw-input boundary suffices for the measured HTML need

The separate exported pure serializer consumes raw Str and applies the
five-character encoder inside the actual emission boundary. Its typed
direct call and dynamic callable both print
`<span>&lt;x&gt;&amp;</span>\n` twice, SHA
`05692df18074dbcf9be1d95aa6b4ec1be6281e5f43a0bcf9256351f2408228ef`,
empty stderr. This fixed HTML text context requires neither hidden
nominal return value nor additional language mechanism. It avoids
trusted-escape provenance claims because it always performs encoding
on raw input at the sink. LAB43 already established separate quoted
attribute and relative URL fragment encoding requirements; this control
does not extend any of those claims to new contexts.

## Decision

Private schemas and factory patterns give useful *static identity*
protection, not robust property/authority provenance. Do not document
private nominal returns as inherently safe escaped values, and do not
export a public alias or nested schema that intentionally assumes
constructibility is forbidden. Even without such exports, contextual
require and dynamic callable checked shape conversion remain. For this
actual HTML use, **prefer existing pure raw-data typed serialization that
escapes as it renders**, not generic safe-string categories or new
syntax. Use nominal identities for their ordinary purpose (e.g.
distinguishing identifiers), validate actual properties at all relevant
boundaries (e.g. existing RelPath), and use real handle authority where
required. No product change or issue filed.

If a future actual workload needs reusable prevalidated/opaque payloads
for performance or authority, register the invariant first and require
the mechanism to withstand not just private name lookup but constructors,
contextual/explicit require, alias/nested schema, dynamic calls, mutation,
and prepared/runtime verification. Such functionality would need
property validation or genuine opaque provenance rather than nominal
shape alone. Current evidence does not establish this need for the
selected caller; no broad language feature, framework or security
guarantee proposed.

## Reproduction and evidence

[Assets](assets/lab45-private-provenance/) contain both original modules,
all 17 exact control sources, status TSVs, checker stdout, all 20 raw
runtime outputs except executable/disposable scratch path normalization,
and original raw SHA ledger (checker timing stderr hashes only). Frozen
prereg manifest verifies unchanged. Final archive SHA256SUMS digest
`b87543903b44bf25bfe8292176404dccdd2403b2aed0d64a37e2285eae3ac172`
(80 files, verified). For both runtime failures, exact raw stderr agrees
normal/forced before normalization, and status 3 with empty stdout.
No timing or author throughput measurement.

Verify the registered binary hashes and prereg manifest; copy all files
from modules and controls into one private module root, run checker once
per control with XSH_MODULE_PATH equal to that root and
XSH_PREPARED_CACHE=off. Use `xsht check --format json FILE` with 30s
timeout. Execute only accepted control names from check-status.tsv with
`xsh FILE` in same root, normal and XSH_INTERNAL_TEST_FORCE_FRAMES=1,
cache off. Compare statuses and raw stdout/stderr (path normalization
only), not stage timing. No actual fleet, browser or live host path
actions are required.
