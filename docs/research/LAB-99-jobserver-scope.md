# LAB-99: Structured cancellation and jobserver capability ownership
Status: registered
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
