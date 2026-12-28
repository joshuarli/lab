No candidate runtime, comparator, or native execution before approval.
Use checked ordinary source and actual generated native dispatch for each
case; validate complete output and diagnostics with exact file offsets.
Freeze exact source files and pinned ordinary output before candidate execution.

Positive: List[Int] bound to a parameter, empty and singleton, indexed
first/last and repeated indexes, alias shared and copied/mutated list
then old alias read. Negative, len, MIN/MAX signed indexes, empty zero
must match the exact current fault kind/message/span, not a Rust panic.
Ordinary source may use a computed/fallible base/index to ensure order;
only existing admitted borrow-place controls qualify, computed base
remains refused as before. Compound stores and get-fallback unchanged.
No selector or receiver duplicated. Ensure exact full diagnostic equality
for two distinct failing index/base expressions and unchanged short-circuit.

At runtime-level unit controls inspect actual distinct LoweredValue storage
variants without assuming source creates them: DenseList(Ints) hit/miss;
DenseList(OptInts) all-present (a checked Int call), boxed List and
SharedList integer hit/miss; optional null must remain generic optional
path, not fast-path admission. Empty and negative/MAX/MIN all forms.
If checked source cannot legally expose any requested representation,
document actual runtime-level test separately, never force invalid IR.
No unchecked pointer/read; no resize/mutation on scalar path. Actual
native gate under existing hook/depth/trace/profile refusal and owned
deadline/SIGTERM controls with exact stack/span semantics; no poll change.

Wrong-control acceptance: replace dense get with unchecked or wrapping
index (negative, end, MIN/MAX detects mismatch/refusal), substitute fault
span (each distinct source location detects), substitute zero for absent
(nil/miss detects), duplicate receiver or index (first error/order detects).
No such mutant ever executed if it risks memory unsafety; model that
mutation with returned wrong value instead.
