## Actual current types; this is a diagnostic fixture, not a measured workload.
use src.core.model
use src.scanner.scanner

type NarrowCursor = {start: Int, end: Int}
type NarrowContext = {function_depth: Int, async_context: Int}
type ExtraCursor = {lab22_extra: Str}
type ExtraContext = {lab22_extra: Int}

pure narrow_cursor(value: scanner.Cursor) -> NarrowCursor { value }
pure narrow_context(value: scanner.CursorContext) -> NarrowContext { value }
pure cursor_width(value: scanner.Cursor) -> scanner.Cursor { value }
pure context_width(value: scanner.CursorContext) -> scanner.CursorContext { value }

eprint "LAB22_POSITIVE_BEGIN"
let word = scanner.first(model.Source(id: model.FileId(5), name: "trace.ts", text: "let α = 1"))
let saved = word
var changed = word
changed.start = 5
changed.context.function_depth = -9223372036854775807 - 1
changed.context.escaped_keywords = 9223372036854775807
changed.context.module_level = !word.context.module_level
changed.context.narrowed += ["temporary"]
changed.context.bindings += [scanner.ScopedBinding(name: "new", scopes: [3])]
assert saved == word and saved.start == 0
assert changed.start == 5
assert changed.context.function_depth == -9223372036854775807 - 1
assert changed.context.escaped_keywords == 9223372036854775807
assert changed.context.module_level != saved.context.module_level
assert changed.context.narrowed == [@saved.context.narrowed, "temporary"]
assert changed.context.bindings == [@saved.context.bindings, scanner.ScopedBinding(name: "new", scopes: [3])]
let restored = {...changed, context: {...changed.context,
  function_depth: saved.context.function_depth,
  module_level: saved.context.module_level,
  narrowed: saved.context.narrowed
}}
assert restored.context.function_depth == saved.context.function_depth
assert restored.context.module_level == saved.context.module_level
assert restored.context.narrowed == saved.context.narrowed
assert restored.context.escaped_keywords == changed.context.escaped_keywords
assert restored.context.bindings == changed.context.bindings
assert restored.kind == saved.kind and restored.source == saved.source

let narrow: Any = narrow_cursor(restored)
assert narrow.require(scanner.Cursor)? == restored
assert narrow.require_exact(NarrowCursor) is Err(_)
assert narrow.require_stripped(NarrowCursor)? == NarrowCursor(start: 5, end: restored.end)
let narrow_ctx: Any = narrow_context(restored.context)
assert narrow_ctx.require(scanner.CursorContext)? == restored.context
assert narrow_ctx.require_exact(NarrowContext) is Err(_)
assert narrow_ctx.require_stripped(NarrowContext)? == NarrowContext(function_depth: restored.context.function_depth, async_context: restored.context.async_context)

let wide_record = {...restored, lab22_extra: "keep"}
let wide: Any = cursor_width(wide_record)
assert wide.require_exact(scanner.Cursor) is Err(_)
assert wide.require_stripped(scanner.Cursor)? == restored
assert wide.require(ExtraCursor)?.lab22_extra == "keep"
let wide_context = {...restored.context, lab22_extra: 123}
let wide_ctx: Any = context_width(wide_context)
assert wide_ctx.require_exact(scanner.CursorContext) is Err(_)
assert wide_ctx.require_stripped(scanner.CursorContext)? == restored.context
assert wide_ctx.require(ExtraContext)?.lab22_extra == 123
eprint "LAB22_POSITIVE_END"

# Same width, wrong field kind; the decoder must not treat this as Cursor.
eprint "LAB22_NEGATIVE_BEGIN"
let wrong_kind = {
  source: restored.source, previous_end: restored.previous_end,
  start: restored.start, end: restored.end, kind: false,
  text: restored.text, newline: restored.newline, diagnostics: restored.diagnostics,
  directives: restored.directives, deferred: restored.deferred, context: restored.context
}
let original_wrong = wrong_kind
var changed_wrong = wrong_kind
changed_wrong.kind = true
assert !original_wrong.kind and changed_wrong.kind
# Same width, correct kinds, wrong field name. Not Cursor.
let wrong_name = {
  source: restored.source, previous_end: restored.previous_end,
  token_start: restored.start, end: restored.end, kind: restored.kind,
  text: restored.text, newline: restored.newline, diagnostics: restored.diagnostics,
  directives: restored.directives, deferred: restored.deferred, context: restored.context
}
let original_name = wrong_name
var changed_name = wrong_name
changed_name.token_start += 1
assert changed_name.token_start == original_name.token_start + 1
assert original_name.token_start == restored.start
eprint "LAB22_NEGATIVE_END"
print "LAB22 current Cursor/Context positive, width and same-arity negative controls ok"
