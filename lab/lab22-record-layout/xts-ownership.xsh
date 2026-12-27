## Current XTS ownership qualification. Consumer modules are unchanged.
use src.core.model
use src.scanner.scanner

type NarrowCursor = {start: Int, end: Int}
type ContextCopies = {before: scanner.Cursor, changed: scanner.Cursor, restored: scanner.Cursor}

pure ownership_width(input: scanner.Cursor) -> NarrowCursor {
  input
}

## Mirrors the parser's selective context restore: retain newly accumulated
## declarations but reset inherited control state and narrowing.
pure ownership_context(input: scanner.Cursor) -> ContextCopies {
  let before = input
  var changed = input
  changed.context.async_context = 2
  changed.context.function_depth += 1
  changed.context.super_kind = 3
  changed.context.narrowed += ["temporarily-narrowed"]
  changed.context.type_params += ["TypeParam"]
  changed.context.bindings += [scanner.ScopedBinding(name: "bound", scopes: [0, 7])]
  changed.context.bound += ["bound"]
  let restored = {...changed, context: {...changed.context,
    async_context: before.context.async_context,
    function_depth: before.context.function_depth,
    super_kind: before.context.super_kind,
    narrowed: before.context.narrowed
  }}
  {before, changed, restored}
}

pure ownership_scan(input: scanner.Cursor) -> scanner.Cursor {
  scanner.scan(scanner.re_scan_greater_than_token(input))
}

let mark = scanner.first(model.Source(id: model.FileId(7), name: "ownership.ts", text: ">>>= // @ts-ignore\r\n /* α */ \\u0074ype 'bad\\xZ\\u9?'"))
assert mark.text == ">" and mark.end == 1
let word = ownership_scan(mark)
let bad = scanner.scan(word)
let drained = scanner.drain(bad)
assert word.text == "type" and word.newline
assert word.directives == [model.Directive(.Ignore, model.Span(start: 5, end: 18))]
assert bad.diagnostics.len() == 2
assert bad.diagnostics[0].code == "TS1125"
assert drained.diagnostics == []
assert drained.directives == word.directives
assert mark.diagnostics == [] and mark.directives == []
assert scanner.scan(mark).start == 1
assert ownership_scan(mark) == word

let snapshots = ownership_context(word)
assert snapshots.before == word
assert snapshots.changed.context.async_context == 2
assert snapshots.changed.context.function_depth == word.context.function_depth + 1
assert snapshots.changed.context.super_kind == 3
assert snapshots.changed.context.narrowed == ["temporarily-narrowed"]
assert snapshots.changed.context.type_params == ["TypeParam"]
assert snapshots.changed.context.bindings == [scanner.ScopedBinding(name: "bound", scopes: [0, 7])]
assert snapshots.changed.context.bound == ["bound"]
assert snapshots.restored.context.async_context == word.context.async_context
assert snapshots.restored.context.function_depth == word.context.function_depth
assert snapshots.restored.context.super_kind == word.context.super_kind
assert snapshots.restored.context.narrowed == word.context.narrowed
assert snapshots.restored.context.type_params == snapshots.changed.context.type_params
assert snapshots.restored.context.bindings == snapshots.changed.context.bindings
assert snapshots.restored.context.bound == snapshots.changed.context.bound
assert snapshots.restored.directives == word.directives
assert snapshots.before.context == word.context

let narrow = ownership_width(snapshots.changed)
let opaque: Any = narrow
assert opaque.require(scanner.Cursor)? == snapshots.changed
assert opaque.require_exact(NarrowCursor) is Err(_)
assert opaque.require_stripped(NarrowCursor)? == NarrowCursor(start: word.start, end: word.end)

print "xts ownership ok"
