# LAB84: Can a typed private byte-builder certificate preserve exact effects?
Status: completed
Priority: P0
Effort: M

Extend LAB75's real positive private image-assembly economics and LAB67
ordered effect/ownership contract into a generic checked interval certificate.
Not another product source heuristic: no new XSQLite/XLD/XTS source, no
compiler/native build, no timings. Prove byte algebra under restricted
premises, preserve original logical validation/failure/poll/cleanup schedule,
and bound what current published XSH source controls actually show.

- Audit exact existing Bytes operations and immutable logical value/owner
  semantics, catchable zero allocation, COW/view reads and concatenation.
- Executable finite BigInt interval reference vs disjoint region certificate,
  exact output and original order; reject malformed lengths/identity/alias,
  unknown storage ownership, overlapping nonempty intervals (source permits
  last-writer-wins, so fallback not error). Empty validated end patch still
  has its original logical effects. Unordered disjoint data can be physically
  sorted only after ordered evaluation/check, no reevaluation.
- Separate modeled logical reserve/zero/write/publish checkpoints, injected
  first checked fault/cancellation and ownership/defer scopes; intentional
  schedule mutants and false proof facts. Model is not authenticated IR
  or physical allocator implementation.
- Independent actual published XSH ordinary/force-marker owned controls:
  immutable view snapshot, full output, error order/fallback, empty/negative
  bounds, ownership/defer/removed temp roots, feedback rejection witness,
  exact external signal after private marker. Candidate actual source analogue
  not proof of original runtime poll/allocator correspondence.
- Refine only if model admission and actual controls predicted. Hold any
  compiler implementation until exact authenticated typed facts, original
  allocation/failure/owner/poll/observer mapping and actual product gate.

See [registration](../../lab/evidence/refresh/2026-12-27-lab84-private-byte-builder-proof.md).

## Typed private-image certificate

Use a narrow closed checked-IR witness (not public language syntax):
an exact lexical owner and logical version, immutable source view IDs
including exact slice start/end/len, exact representable N and actual
typed source byte data, ordered descriptors each recording original
operation/checked failure span, operand evaluation and receiver version,
source scope, original checkpoint/observer identities. Recompute from
verified IR and ownership evidence; never trust optimizer Boolean facts,
spelling, unrelated length or same backing Arc.

**Byte proof.** For every descriptor (s,l) require 0≤N≤i64::MAX and
target usize representable, 0≤s≤N, 0≤l≤N−s, l exact source frozen
Bytes view length. This avoids signed overflow in s+l and implies end≤N.
Authenticate in original source-order where checks occur; arbitrary
permutation only for physical layout after all original producer/validation
effects are frozen. Nonempty intervals sorted by start satisfy
s_i≥previous end; insert gap zeroes length s_i−previous end, append exact
immutable data, advance end=s_i+l_i. Finish gap N−end. All lengths
nonnegative and sum N telescopically; disjoint coverage reproduces the
original zero-initialized image plus ordered patch writes at every index.
Empty interval at N or inside another region covers no byte; it **still
has original evaluation/validation/failure/defer/checkpoint semantics**.
Positive overlap not necessarily invalid source (last writer wins); refuse
this proof and select original path, not a new runtime error.

**Ownership and visibility.** Exact private unique logical owner and no
escape, mutable alias, feedback read of evolving target, callback/defer
capture of intermediate state, partial publication, unknown dynamic loan,
or source identity observation. Frozen external immutable input slices
must retain value/version even if sharing backing. Old value snapshots
must stay valid. If deallocation/ownership of capabilities is coupled,
unsupported scope/transfer/cleanup failure must refuse unless full existing
rules are accounted for. A source operand whose content is derived from a
prior write cannot be pre-frozen before that write; actual feedback
counterexample changes bytes. Safe Rust/COW only; no unchecked pointer,
uninitialized exposure, or rewriting verifier logical identity.

**Source order and resource/fault boundary.** Preserve exact original
evaluation once, ordered checked errors and primary failure, original
logical poll sites and observer/source mapping; no skipped empty/zero or
per-byte events on the basis of output equivalence. Candidate physical
sort/emission occurs only in certified nonobserved private storage.
Source references may permit overlaps or later failures: choose fallback
before effects based on static/verified already immutable descriptors, or
prove a nonduplicating staged fallback (not in this narrow contract).
Never evaluate/perform callbacks twice because optimized plan rejected.
The prototype's allocationSchedule premise must be rederived, not asserted.

Actual bytes.zero checks negative size/usize and try_reserve_exact,
returns catchable allocation Error at its original site. with_bytes_arc
checks patch_range with checked addition and Arc::make_mut, restores value
on refusal; view copies exact slice. Existing lowered_bytes_concat checks
List[Bytes] and then chunks.concat(), no identical catchable allocation
contract. Replacing a checked early zero with a late concat or new
checked gap allocations changes failure availability/order; model includes
late-reserve counterexample. A true generic implementation needs an
already checked original reserve/storage owner at its required point,
same error location and semantics, no unproved additional fallible storage
event; simply allocating zero then concatenating again is not that proof.
Original LAB75 List[Int] builder has different allocation/error details
that must be independently audited before replacing it. If no certificate
can prove equivalent allocation/checkpoint/observer behavior, keep source
path. Do not silently treat OOM/limits or cancellation as purity.

**Integration gate** existing typed FullVerifier/ownership evidence must
authenticate every logical binding/version/region, actual byte call
identity, operation/range/guard dominance and exact scope/checkpoint
mapping; fail closed on writes to inputs, unknown callbacks, branch/loop
region, exception/interrupt, dynamic bounds not authenticated, borrowed
mutable source or stale derived view. In observer modes preserve exact
original events/spans or fall back (actual analogue traces visibly differ).
Validate all malformed/forged schema/owner/length/overlap controls, real
late external cancellation and cleanup/primary failure/transfer control,
checked allocator-failure site and original logical poll correspondence,
exact full product native/reference output and measured benefit. The
physical optimization must not require new services, DB-specific builtin,
unsafe access or global generic solver. Measure actual allocation/copy
traffic before promotion. No native compiler or production experiment here.

## Decision

**Refine a generic verified private interval image-builder contract; hold
actual compiler and receiving-product implementation.** [Actual model and
runtime outcome](../../lab/evidence/refresh/2026-12-27-lab84-private-byte-builder-proof.md#actual-outcome--2026-12-27-utc):
175 arithmetic checks zero mismatch, 4,655 finite plans with 963 admitted
exact bytes, 268 overlap refusals, six triple permutations, all fact/view/
schema negatives rejected; 17 modeled allowed logical replay checks zero
divergent and all seven unsafe schedule variants diverge. Actual published
38 source controls, 18 same-shape traces, real root lifetimes and six
controlled late-signal outcomes pass. Byte algebra and actual source
witnesses are strong, but source-shape call traces differ and allocation
exhaustion/original native checkpoint mapping remain unproved. No claim
authenticated IR, physical allocation, actual optimized runtime or
shipping speed.
