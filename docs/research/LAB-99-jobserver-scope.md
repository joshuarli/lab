# LAB-99: Structured cancellation and jobserver capability ownership
Status: completed
Priority: P1
Effort: M

Question: can existing XSH lexical ownership replace explicit
worker-cancellation loops in a real resource-bearing Buildlib
pattern only when token reader ownership is deliberately separate?
Test actual private FIFO token conservation, nested transfer and
borrow/alias, early failure and timeout cleanup, and foreign
authority boundary. No new grammar, product change or generic
scheduler claim.

[Registration and evidence](../../lab/evidence/refresh/2026-12-27-lab99-jobserver-scope.md).

## Decision
All 10 actual runtime cases in both interpreter routes match frozen
predictions. Explicit and separated worker lexical cleanup reproduce
primary error and token count1, nested borrowed reader survives
and drains; blind co-owned cleanup cancels reader after token read,
loses token despite both handles reaped. Deadline and opaque
foreign-evaluator controls pass. Existing language is sufficient
with deliberate ownership boundary **and explicit token drain**,
not blanket replacement of actual scheduler cancellation. No new
grammar/API or production change, no actual full scheduler claim.
