# Prospective varying-input native/Rust code-quality measurement

Scope: private source-only design, not executed. XLD owner commit
2ade929da4d1278e601aa9fe5b3ba24ef1d29f15, existing quiet-window ordinary
ratchet anchored to XSH ed6672896e713b85393110267d030d65f04df7c6. Preserve
all six canonical baseline inputs, outputs, counts, raw receipts,
quality-report.xsh, quality.sh and conformance/quality.tsv unchanged.
No replacement or cross-inference to whole-link weighted coverage. This
packet proposes one independent, optional amplified comparator; review
and explicit owner coordination before any implementation or run.

## Exact source ground

| path at XLD 2ade929d | Git blob SHA |
|---|---|
| evaluation/native/quality/kernels.xsh | e743069c172cc58937c481c9d67d1c02647790a4 |
| evaluation/native/quality/parity.rs | 056218d46ae958f9422cc5848d036036881ffb87 |
| evaluation/native/quality/run.xsh | f4babf87500499a4821442f1c93fabe217871bd7 |
| dev/quality.sh | c1762024c2b011ebac7fd14dda9a9dd9cf7f6bcd |
| conformance/quality.tsv | e12b89e11737659333d932eb54e58e24a73d2461 |

Current median Rust user CPU in whole milliseconds: search 4, merge 4,
wordmix 1, adler/list/elfread 0. This is insufficient for meaningful
speed-ratio precision. Existing repeated constant inputs in adler_loop,
listsum and merge may allow invariant work elimination; source alone
does not establish whether optimization actually occurred. Current
runner truncates user_ns to milliseconds. The new comparator addresses
both issues without changing the existing ratchet, or making predictive
native-speed promises.

## Frozen algorithm and input schedule

Keep each existing inner function exactly as authored, same branch,
integer arithmetic semantics, index checks, little-endian interpretation,
modulo, list representations and merge order. Add only outer drivers in
separate prospective copies, one compiled wrapper per kernel, no
per-iteration interpreter crossings. Rust driver uses original optimized
functions and native wrapper calls original kernels on the same input
schedule. Preserve existing noinline on parity functions. No artificial
inner-loop black boxes, volatile reads, extra allocations or helper calls
specific to either engine. Any required new syntax or unadmitted wrapper
is HOLD rather than silently switching to interpretation.

Each bank contains 64 distinct deterministic variants. Bank construction
in argument-driven setup before the wrapper; concrete command arguments
declare start=17, odd step=37, initial variant basis j=0..63. Each
index j=(start+step*k)%64 for chronological batch k=0..B-1; implement
using an incremented index, one addition and bounded reduction. Start and
step supplied at runtime, validated (0<=start<64, 1<=step<64 odd).
No embedded precomputed expected outputs in driver, no memoization or
lookup of computed kernel results. Bank input collection only.

| Kernel | Unit inputs at variant j | Inner count |
|---|---|---:|
| search | starts[i]=i*(12+j%4)+j//4, i=0..255, size4096 | 1024 |
| wordmix | seed2685821657736338717+j | 1024 |
| elfread | data[i]=(31*i+7+j)%251, i=0..65535 | 1024 |
| adler | same distinct Bytes bank (64KiB each) | 1 |
| listsum | values[i]=16*i+j, i=0..255 | 1 |
| merge | A[i]=16*i+j; B[i]=16*i+j+(j%8), i=0..255 | 1 |

Every list strictly ascending, all starts nonnegative and max3936, less
than size4096; locate retains its original first-bucket behavior for values
before starts[0] rather than imposing a new algorithm. Merge bank includes
the all-duplicate interleaving j divisible by8, with unchanged first-left
tie preference and nonnegative values relative to last=-1. Negative
wordmix results intentionally preserve exact two's-complement signed i64
reinterpretation of unsigned xorshift. Each shift/XOR step wraps at the
64-bit word width with logical right shift; the terminal word is
reinterpreted as signed i64 only for the observable unit result, matching
XSH word operations and incumbent Rust u64 cast. No signed right shift. No replacement by big-int at
runtime. Exact intermediate bounds: n*37 at n<1024 <=37851; search value
indexes <=255; byte sums limited by NMAX reduction; 64KiB data;
merge maximum value 4150 and <=512 selected items; listsum terms small;
elfread offset within data.len()-8. Adler-32 final output is below 2^32;
the premod high accumulator within an NMAX block is bounded by
65520+5552*65520+250*5552*5553/2 (<2^33), since bank bytes are at most250.
The separate observer product+residue stays below 258 million.
All original successful arithmetic is in i64 range; no wrap needed
except the original word operations. Python oracle independently uses
unbounded values, unsigned mask at each xorshift step, bisect and zlib for
independent closed-form reference. It computes exact full signed unit
values, not just reduced residues, and separate fold.

For each actual unit result v, perform one output-dependent observer:
r = v % 1000003; if r<0, add1000003;
acc=(acc*257+r)%1000003, starting acc=0. This has one bounded multiplication and addition, residue normalization
and reduction per batch, never per inner iteration.
An independent oracle expects final acc and exact batch count as output
with fixed formatting. It is a noncommutative order-sensitive control,
not cryptographic uniqueness; collisions possible and therefore do not
substitute final fold for per-variant exact semantic output comparison.
Supplemental controls (swap the first chronologically adjacent distinct
result pair selected by the independent oracle before any engine run,
skip first unit, wrong schedule start offset 18) must differ in the
independent oracle for each kernel; if no distinct pair or a collision
occurs, HOLD and report rather than claim control detects it. The index
is selected deterministically from the frozen independent algorithm,
never from observed engine output. Actual bad-output tests are checker/oracle-only, never malicious.
No forced artificial inner arithmetic: observer-only gate below.

## Semantic acceptance before timings (separate future authorization)

Freeze exact generated wrapper sources and both engine/toolchain identity,
including XSH full source revision, pinned native runtime/Forge, Rust
compiler/backend, target, source hashes, input bank SHA and command
schedule. Distinct reference pins: XLD tools.toml at 2ade929d Git blob
7d6c833421d7c244abcf5e3a04fd1a3a1060357a locks the official ordinary x86-64
musl release34d13701b43f9850420efc98e68b0f87bec74565, xsh SHA256
97807843b025a8194718a85f7beb5da2a6678261fa739e20995b1ab5bb6d4ad8, xsht SHA256
2ef6ee8fd31b3134ad2c1e617271bf8cdc4830fca0226b665c8cca8d289e1fd9.
This is the proposed bounded ordinary reference pin, not native timing
source ed6672896. Existing quality runner calls image /opt/xsh/xsh;
that command path alone does not prove executable identity with tools.toml.
The future paired timing source revision and optimized Rust toolchain
must be independently frozen and verified; no equivalence assumed.
Do not implicitly checkout moving refs or use dirty source.
Retain original canonical six counts and reference rows, existing ordinary
ratchet unchanged. For each six kernels, every bank variant j exactly
once on actual pinned ordinary XSH both default and forced frames plus
actual checked Rust reference (same source algorithms compiled with
overflow checks). Compare all 384 exact signed values, full stdout bytes,
empty stderr and status0; no normalization except declared directory
prefix. Production optimized Rust and actual installed native package
must also match these outputs and small fixed schedule folded outputs
for B=1,2,64,65. Native witness must prove each compiled wrapper and
relevant inner kernel dispatch; no admission from raw inventory.
Do not run optimized timing unless these pass.

Add ordinary reference-only bounds controls for existing u64_at/u64:
fixed bytes 00 01 02 03 04 05 06 80 and eight-byte buffer, indexes
0 (derive exact signed value from oracle),
1 and -1 return sentinel -1 where valid ordinary source type can express.
Existing Rust u64_at takes usize; negative is NOT a parity arm because
the incumbent signature cannot express negative. Require exact 8-byte
positive index0 signed little-endian and index1 out-of-range sentinel,
plus XSH separately negative sentinel. Check full signed values rather
than low-16 mask alone. Other source-defined input controls for locate
value -1, size4096 return -1, duplicate merge at j=0, zero count all
zero results except wordmix count0 returns initial seed. These are
ordinary valid inputs; no invented error path or overflow input.
If new wrapper accepts invalid schedule start/step/count it is HOLD; no
native boundary/security stress, just typed ordinary input validation.

## Prospective measurement only after semantic gate

Single quiet, owner-approved x86_64 host slot; nothing run here. Existing
run.xsh records /proc/loadavg first field after each process and at phase
start/end; it does not enforce a quiet threshold. Prospective policy
for this separate screen is 1-minute load <=6.00 at phase start/end and
immediately before/after every timed child, including calibration and
observer controls (historical quiet baseline reported 4.0–5.9).
Record raw load strings and parse as a finite nonnegative decimal;
missing/unparseable or any value >6.00 ends the screen HOLD with all
raw measurements preserved, no retries/reclassification. This is an
explicit prospective gate, not proof that the historical baseline had
this enforcement or that instantaneous contention is absent. One
frozen source/binary identity all runs, no codegen optimization edits or
compiler-provider substitution. Use fresh process per arm, identical
target/cwd/env, no warm application process. Both are warm host caches
after one untimed qualification/warmup; build and artifact acquisition
not timed. Cold build, fresh install and production ratchets separate.
Record exact phase (fresh-process warm cache), host load, command,
nanosecond user/system/wall/RSS and full stdout/stderr/status; native
dispatch witness collected in separate untimed exact qualification with
witness logging OFF for timings. No variance cancellation by subtracting
startup from each result. Retain separate startup+bank setup and
observer-only control: same driver/bank/output fold without kernel,
using already independent exact unit values as untimed-control input
only, never timed real arm. This measures observer contribution but
never substitutes for computation. Gate each engine's observer/setup
combined median <=10% of real whole-arm user time; otherwise HOLD
rather than subtract and claim kernel comparison. Because setup alone
can be material for short loops, require this actual bound. If repeated-call wrapper/dispatch overhead is not captured
by control or dominates a small adler/listsum/merge unit, hold micro
comparison and label measured whole-arm overhead instead.

Rust-only calibration values B in (128,512,2048,8192,32768,131072,
524288,2097152) in order, one actual fresh-process per size, each <=5s
wall, first user_cpu>=150ms selects fixed B (both engines). No adaptive
native-driven count selection. If none within cap, HOLD. Freeze chosen
B and exact computed oracle before paired timing. Five paired fresh
process rounds alternating N/R, R/N, N/R, R/N, N/R (or balanced ABBA
follow-up explicitly separate, not pooled). Same exact bank/schedule
and output count/fold each arm; all status0 and empty stderr. Require
final Rust user CPU median >=100ms, retain each untruncated sample,
median/range/MAD and whole-process ratio with units. No division by
zero, no per-round ratio averaging, no extrapolation to interpreted
ratio or XLD weight. If any mismatch/cap or unquiet environment,
record raw and HOLD, no silent retries. Do not compare amplified median
to existing canonical ratchet as equivalent workload.

Disassembly / generated code review is mandatory before any timing
claim: both drivers actual computation and relevant call or verified
inlined operation inside chronological varying loop; no invariant
hoist/reduction to lookup of computed results, no dummy work, no
selected-native absence/fallback. Check actual optimized Rust assembly
and native generated source + executable disassembly for dynamic bank
loads, real inner operations and iteration count; permit legitimate
same-input algorithm vectorization/inlining if computation still occurs.
Do not infer no-hoist from source-only noinline. If evidence absent or
algorithm contract unequal, HOLD rather than retrospectively changing
one comparator. No benchmark claims from the standalone oracle.

Resources: one serial slot, 1GiB address space/RSS ceiling per runtime
arm, bank input memory <16MiB (one Bytes bank ~4MiB + lists), scratch
<=256MiB excluding prior owner-authorized verified build cache, each
bounded ordinary semantic cohort <=15s/mode/kernel (no full amplified
interpretation), Rust calibration arm <=5s, final Rust <=10s/native
<=60s each, overall screen <=15 minutes excluding separately authorized
build. Explicitly HOLD any unfinished kernel. No host access, cloud
correction attempt, code mutation, or running oracle at this freeze.
