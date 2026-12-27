# LAB-59: Compose plain path literals into the XSH lexer
Status: running
Priority: P1
Effort: M

## Summary
Extend LAB-55 with actual p-prefixed noninterpolating single/triple
path literal lexing. Preserve PathString token identity and separate
exact decoded parser text (un-normalized path spelling); no filesystem
or runtime Path construction. Escaped dollar, UTF8 escapes and triple
literal content before any runtime interpretation; fail closed on
unescaped interpolation-like markers, invalid escapes or invalid UTF8.
No raw rp prefix exists; formatted paths, globs, and bare paths remain
out of scope.

## Design
[Pre-registration and source pins](../../lab/evidence/refresh/2026-12-27-lab59-path-literals.md).
Use actual lexer/parser distinction, same fixed prior corpus, genuine
path byte/text and refusal controls. Separate typed path literal record
from ordinary Str, not claiming evaluated Path semantics. No
production/native/full frontend qualification.

## Decision
Pending.
