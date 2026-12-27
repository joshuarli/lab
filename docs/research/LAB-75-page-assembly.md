# LAB75: Can private packed page assembly replace boxed-byte construction?
Status: completed
Priority: P0
Effort: M

XGit current cd979594918b31d22056ac5cf6385da2b317212e is Rust-only and forbids
performance work before correctness gate G6, so do not treat as an XSH product
or tune it. Choose XSQLite runtime codec path independent of preparation lanes.
Current exact page.encode validates cell content then materializes full page_size
List[Int] with zero append loop, writes header/pointers and every cell byte,
then converts to Bytes. This is a candidate **generic compiler/private builder**
experiment, not an XSQLite production tuning/benchmark or C6 promotion.

- Prospective source gate on actual six-page replay-owned DB, unchanged exact
  page.decode/encode, full exact encoded images and complete profile of targeted
  page codec operation. Previous LAB29 whole replay profile censored: don't
  use as allocation denominator or rerun it.
- If gate material: freeze a private A/B copy source-level hypothesis for only
  final page emission (front header/pointers Bytes, zero gap, ordered encoded
  cell chunks, zero reserved tail; all prior geometry/cell/offset/error checks
  in original order). Real bytes, first errors, alias and retained snapshots,
  actual prior fixture coverage and malformed/edge controls; no writes to
  actual source or DB.
- Measure matched ordinary execution alloc requests/bytes/peak thread
  balance with same published product and exact outputs, no timing/RSS or
  consumer speed claim; independent verification alongside LAB67 ordered effects.
- Removing per-byte loops changes potential poll schedule and allocation
  availability; only an economic source-level hypothesis, not proof for
  compiler legality. Even positive must hold until actual typed verifier
  and exact checkpoint/resource/observer/failure qualification.

See [registration](../../lab/evidence/refresh/2026-12-27-lab75-page-assembly.md).

## Exact private emission proof boundary

The actual candidate changes only final private assembly in a pinned copy;
all previous validation/encoding and count/fit/offset failures remain.
Proof for accepted finite page geometry, not general optimizer:

- Valid page_size in {512,...,65536}, usable_size ≤ page_size,
  reserved_size=page_size−usable_size ≤255. The existing pointer check
  establishes ptr_end ≤ usable_size. Existing cell loop validates each
  encoded chunk and remaining capacity; `total_cells=Σlen(chunk_i)`,
  `content_start=usable_size−total_cells ≥ ptr_end`.
- Original image initializes all zeros, writes prefix/header and
  two-byte pointer entries below ptr_end, then each ordered chunk into
  disjoint consecutive positions starting content_start. Existing
  per-cell position≤65535 validation retained exactly; after all chunks,
  position==usable_size. All originally untouched bytes remain zero.
- Candidate front length ptr_end with identical writes; zero-gap length
  content_start−ptr_end; same ordered chunk bytes totaling total_cells;
  zero-tail page_size−usable_size. Sum exactly page_size, regions disjoint,
  no arithmetic overflow under exact validated geometry. Empty 65536
  content_raw=0 preserved, page1 header prefix, reserved tail, interior/
  leaf kind, varint cell encoding, overflow links all retained.
- This proof explains successful **bytes** under validated premises; actual
  candidate still introduces bytes.zero and concat at later locations and
  removes per-byte loop polls/evaluation. It does **not** prove first
  allocation/resource failure, interrupt checkpoint alignment, trace/observer
  source spans or complete runtime semantics (LAB67 real short-prefix
  cancellation counterexample). Unknown power of allocation/observer
  evidence is not a purity/owner grant. Do not special-case SQLite in XSH
  or directly promote local source experiment to production.

## Decision

**Prioritize a generic private byte-image builder/emission proof experiment
if the native integrator can authenticate the legality, hold source/production
promotion.** [Actual LAB75 evidence](../../lab/evidence/refresh/2026-12-27-lab75-page-assembly.md#actual-matched-phase2-outcome-2026-12-27-utc):
new complete five actual replay page targeted profile page.encode 5 calls,
64.763% root-request attribution (not whole SQL); 8/8 direct A/B controls
and 32/32 existing relevant test executions (zero skips), every re-encode
verified exact reference bytes including independent error/alias checks.
Six actual matching ordinary alloc reports show −77.88%/−81.78% requested
bytes, −39.97%/−39.65% peak thread balance, exact repeat, no timing.
This is the strongest actual source-level memory mechanism for this codec
stage, not proof of product speed/capacity or accepted compiler optimization.

Next narrowly scoped compiler design: exact immutable byte chunks, validated
disjoint ordered destination intervals and representable total size; unique
private builder owner, no alias/escape/partial publish, preserve existing
checks/failure/observer events and original source checkpoint positions
(including loop bodies that are logically removed). Require exact allocator
fault semantics or verified nonfailing private operation contract and no
safe-exit resource changes, structural FullVerifier proof not trusted
Boolean. Start generic byte assembly verified rewrite, no database-specific
intrinsic, unsafe pointer API or new global solver. Independently test forged
interval/length/owner, overlapping and gapped intervals, non-byte widths,
empty and 65536 bounds, arbitrary original zero fill/overwrite order,
retained Bytes aliases, malformed input first diagnostic, exact ordinary/
forced trace and external deadline/interrupt cleanup at original events.
Require actual matched full XSQLite current qualification gate (C6 as
owner policy), static musl/Crabc x86/arm64, real end-to-end product
economics and owner approval before changing receiving product. No
XSQLite source, release or consumer changes in LAB75.
