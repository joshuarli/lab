# LAB-70: An independently queried XSH expression frontend slice
Status: completed
Priority: P1
Effort: L

## Summary
Build a callable XSH source-start expression parser over LAB63's
qualified lexer, using a bounded Pratt grammar with positional calls,
groups, unary and binary operators. Produce typed span tree with
explicit refusal on unsupported/malformed input. Compare complete
tree structure against the published Rust parser's actual structural
query interface, not a hand-reconstructed reference parser.

## Design
[Pre-registration and exact oracle boundaries](../../lab/evidence/refresh/2026-12-27-lab70-expression-frontend.md).
Official lexer/grammar corpus does not export expression trees.
Use real independently selected source expression fragments, published
xsht ast parser status/CST group spans and exhaustive precedence-free
parenthesized query alternatives through actual xsht grep. Unique
full-shape query match required for a qualified structural case.
No source evaluation or compiler/native/product integration.

## Decision
**Refine narrow callable parser slice.** Fixed72 actual expression
fragments,228 actual published Rust parser/grep queries,126 precedence-
free alternatives.53 unique complete structural matches,254 source-
extent nodes and30 actual CST group spans matched exactly by callable
XSH parser;8 genuine Rust-wrapper malformed diagnostics and8 scope
refusals, no partial AST;3 CLI leading-dash oracle holds. Both exact
precedence/associativity mutants fail as intended (3/6 tree diffs).
Ordering and unary ! positives absent; no raw AST span/full frontend,
semantics/native or production claim. Code and full actual query
receipts, replay and precise boundaries archived above.
