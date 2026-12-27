# LAB75: Can private packed page assembly replace boxed-byte construction?
Status: in progress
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
