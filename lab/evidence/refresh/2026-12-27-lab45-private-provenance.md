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
