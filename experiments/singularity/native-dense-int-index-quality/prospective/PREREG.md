# Native quality: typed dense Int indexed read (private prospective source study)

Exact base XSH 34d13701b43f9850420efc98e68b0f87bec74565; XLD
b392fad3ae3e81d596a571b344135b5269f1f2a8. Frozen six owner files and
their Git blob ids in SOURCE.tsv. Runtime 05eb5138, translator eecb93b0,
tracked generated code d0ce1cc5. Current generated_cases.rs 172,174,
851-858 shows rt.list_at(...At)?.int(); runtime 823->1074->1016 generic
dense get into LoweredValue then ReadValue then int; eval.rs 026a3f56
2514-21 dense get; checked arithmetic already inline/cold (557-588).

One factor: typed List[Int] borrow-place scalar Expr::Index only, use
inline scalar helper directly reading DenseList::Ints with equivalent
signed usize conversion and checked vector get, same original At/fault;
other representations fall back to rt.list_at()?.int(). No widening
admission, computed receiver support, optional scalar or raw representation
change. No arithmetic/poll/call/store/width/ANF edits. Original source
fixtures retained; generated baseline excerpt is tracked source, not
machine-code attribution. Real codegen may already remove generic work:
if exact A/B assembly lacks material difference, reject mechanism.

Six unchanged original owner kernels are compatibility checks, exact
historic counts/checksums retained separately. New prospective varying
driver uses runtime seed 1,6, four arrays of 256 i64 values, matching
offset and rotation; original XSH kernel definitions unchanged, Rust
function definitions unchanged except remove inline(never) in derivative
for strongest optimized comparator. Rust -O -C overflow-checks=yes same
target, target CPU flags; no Rust-only black box. The comparator covers
only valid-domain mathematical outputs; full failure/diagnostic semantic
qualification uses ordinary interpreter and actual native paths, not
Rust panic equivalence. No broad assertion of equal XSH/Rust semantics.
Freeze source, exact args/oracle and assembly comparison before run.
For each varying kernel seed 1/6, blocks 4 is correctness; 256/2048
are fixed small/amplified timing (not selected after measurement).
No timing if actual asm shows eliminated/hoisted work in either arm
relative logical counts; inspect actual loops and access instructions.
Whole process timings include driver/setup; keep setup independently
reported and same work. Separate actual dispatch witness run, never
time diagnostic mode. Record exact A/B source/build flags/target/tool
and output artifact hashes, generated Rust and actual disassembly.

Match ordinary interpreter output for unchanged sources, full native
case controls, original six kernels and varying oracle. Use explicit
negative controls in INDEX-ORACLE.md, prospective freeze actual sources
and baseline diagnostic bytes before any candidate execution. No broad
qualification from this paper fixture. System/host timings from direct
wait4 (ns precision), wall and RSS, CPU affinity/quota/load/steal/context;
one isolated child, stable host, no host request yet. Frozen serial
order AA BB in ABBA blocks (A B B A, B A A B), separate correctness,
compare both seeds and sizes. Require AA and BB CPU spread <=5%, wall
<=10%, host steal <=5%, each amplified measured CPU >=0.5s or HOLD
ratio (including Rust if below). Retain all raw runs, no retry or
posthoc change. Conservative keyed maxB/minA <=0.90 (>=10% reduction)
on at least two of search/listsum/merge for both amplified seeds and
no >5% repeatable CPU regression on unaffected controls; report all
results, not just wins. No timing claim if gate fails. Original six
kernels only equal historical valid inputs/checksum, earlier Adler
hoist excludes its Rust nominal visit denominator. Actual XLD/XTS
full compile and workload qualification on exact same candidate plus
native dispatch are mandatory before promotion; no whole-program
performance prediction and no promise of <=2x. Existing native tool
and exact whole XLD fixture absent, no local heavy build or runtime
authorized in this source-only phase.
