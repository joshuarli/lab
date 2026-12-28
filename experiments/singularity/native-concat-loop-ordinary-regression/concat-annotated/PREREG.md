# Owned list concat ordinary witness, prospective

Exact owner #1776 merge5759860f8c253649e1a9f6800fe44f03214438ce,
translator a83e9a83d8de7cc0d84923147c7646d5356bec86, runtime
c34b68774024bd8615b0947318f50197efb14760, generated
4f4d82f9b1204070206cb7893b1c277d03f021fa, ordinary lowered_ops
a9619ffd1f8da1e83632aa7c7695b3a1ca055a8d. Current source stages left
only for calls(expr), computed right through whole() remains inline
in shared rt.list_concat. Existing owner generated case tests
computed LEFT then place RHS. This is source E0502 risk, not actual
native compiler result; no native-lex binary available. Proposed
future ordered owner discipline left V then RHS R/local owner then
outer call, preserving exact first fault and transfer/COW. No
competing admission or owner patch.

Ordinary independent control on available exact prior official
x86_64-musl pin35e375a971999a07faafd7267932d69277ee4d91, not current
native source. Positive 15 booleans all true: computed RHS calls
and comprehension, retained left alias after left/result mutation,
self-concat snapshot, empty operands, nullable integers and wide
text value semantics. No claim actual physical representation from
ordinary output (source supports Dense Ints/OptInts, shared/plain).
Fault controls distinct named functions: left_rows bounds before
right_items division when both fail, then successful left followed
by division fault. Freeze expected status3, empty stdout, diagnostic
contains "list index" for left only (not "division by zero"), contains
"division by zero" for right; actual full stderr/source spans retained.
Checker all expected rc0, stdout empty and one check-success stderr
line. Order positive then left-fault then right-fault, each checker
then default then forced-frame, stop first unexpected refusal/fault
or output mismatch, no retry or coercion. Force XSH_INTERNAL_TEST_FORCE_FRAMES=1,
cache off, AS1GiB/30s per process, clean env/owned HOME/TMPDIR;
version and exact archive digests before runtime. Only owned synthetic
ordinary fixtures, no source changes, host/CI/release/native build.
