# Stage2 add-only prospective parser boundary treatment

Original donor46 unchanged. Before any code edit or new runtime, freeze
`parser-boundaries.json`: actual pinned product success expected for all four
sources; stage baseline/ref and product checker/runs required. New model one
positive (wide record list containing old List[Int] leaves); three explicit
hold boundaries (old oversized Int list, old oversized non-list expression,
variable-width record-list field). Dense16 donor literals demand larger
preframed expression tokens and opens; original bounded `parse_tokens` has
≤96 tokens/≤16 opens, so admission beyond that is allowed only on a specific
general typed-record-list-literal extension, not global grammar relaxation.

Preserve normal `parse_tokens` and `parse_expression` behavior, old parse
nodes and refusal limits. If ordinary expression bounds fail, a bounded
preframed fallback ≤512 tokens /≤64 opens may parse with the same operator,
comparison, call-glue and logical constraints. Identify one actual list
literal subtree whose replacement by an atom leaves an ordinary ≤96-token /
≤16-open envelope; separately each top-level literal element token slice
must satisfy old preframed bounds. Mark only the qualifying widened list AST
node (not nested ordinary Int lists). Lowering must refuse the marked route
unless it resolves to an admitted homogeneous `List[record]`; old List[Int]
and unrelated non-list syntax stay bounded. Root requires actual donor
baseline and named old/new boundary receipts before edits. Keep maximum16
record elements and all original type/fuel limits; cap17 explicit model hold,
no arbitrary expansion. Ordinary foreach header scans balanced bracket/paren/
brace groups only on the new route, old range parser path unchanged.

The extended preframed parser is opt-in only on source compilation with
validated record schemas; existing public expression/function/control parser
entrypoints keep the default old bounds. An oversized Int list in a
schema-bearing source still cannot execute via the marked route: typed
lowering explicitly refuses it rather than changing old List[Int] semantics.
No-schema sources and non-list syntax retain their old parser-entry bounds.
