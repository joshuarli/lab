# LAB-43: Typed HTML emitting from existing XSH
Status: completed
Priority: P1
Effort: S

## Summary
Test an actual existing fleet HTML fragment before proposing new language
or library substrate. Distinguish typed data/layout from context-specific
escaping and trust provenance, rather than propose browser or frontend
framework.

## Design
[Registration](../../lab/evidence/refresh/2026-12-27-lab43-typed-html.md)
fixes Stuff's real search-result rows, exact output oracle, released XSH,
typed handwritten renderer and adversarial controls. No real project
execution, source changes, browser, API, model, or sealed tasks.

## Decision
Eleven checker controls and twelve normal/forced runtime arms pass the
frozen expectations. Eight actual Stuff search-result rows and four
independent adverse rows render byte-identically against the existing
golden/independent oracle using ordinary typed records and pure functions.
Retain generic text.template raw semantics; context-specific HTML
escaping and URL fragment encoding belong at the rendering boundary.
Distinct nominal wrappers reject mistaken categories statically but both
direct constructors and Any.require can create unescaped payloads, so
identity is not safe markup provenance. Prefer this bounded library-level
direction, no grammar extension, browser/framework recommendation or
production changes. See the [exact receipt](../../lab/evidence/refresh/2026-12-27-lab43-typed-html.md).
