## Actual current XTS Cursor scope restoration witness, distinct from native forwarding.
use src.core.model
use src.scanner.scanner

type ExtraMarker = {extra_marker: Int}
type ExtraContextMarker = {context: ExtraMarker}
type ReadPair = {middle: scanner.Cursor, final: scanner.Cursor}

pure seq_transition(input: scanner.Cursor, arrow: Bool, body_async: Int, body_yield: Int) -> scanner.Cursor {
  var s = input
  if s.context.arrow_parameters != arrow or s.context.async_context != body_async or s.context.yield_context != body_yield {
    s.context.arrow_parameters = arrow
    s.context.async_context = body_async
    s.context.yield_context = body_yield
  }
  s
}
pure batch_transition(input: scanner.Cursor, arrow: Bool, body_async: Int, body_yield: Int) -> scanner.Cursor {
  var s = input
  if s.context.arrow_parameters != arrow or s.context.async_context != body_async or s.context.yield_context != body_yield {
    s.context = {...s.context, arrow_parameters: arrow, async_context: body_async, yield_context: body_yield}
  }
  s
}
pure seq_restore(input: scanner.Cursor, outer_block: Int, outer_braces: Int, scopes: List[Int], function_scope: List[Int]) -> scanner.Cursor {
  var s = input
  s.context.block_depth = outer_block
  s.context.brace_lists = outer_braces
  s.context.scopes = scopes
  s.context.function_scope = function_scope
  s
}
pure batch_restore(input: scanner.Cursor, outer_block: Int, outer_braces: Int, scopes: List[Int], function_scope: List[Int]) -> scanner.Cursor {
  var s = input
  s.context = {...s.context, block_depth: outer_block, brace_lists: outer_braces, scopes: scopes, function_scope: function_scope}
  s
}
pure retained_middle(input: scanner.Cursor) -> ReadPair {
  var s = input
  s.context.block_depth = 41
  let middle = s
  s.context.brace_lists = 43
  {middle, final: s}
}
proc checked_late() [error] -> Result[Int] {
  error.fail("late")?
  Ok(0)
}
proc fail_after_first(input: scanner.Cursor, batch: Bool) [io, error] -> Result[Int] {
  var s = input
  defer { print f"cleanup {s.context.block_depth}:{s.context.brace_lists}" }
  errdefer { print f"error-cleanup {s.context.block_depth}:{s.context.brace_lists}" }
  if batch {
    s.context = {...s.context, block_depth: 41, brace_lists: checked_late()?}
  } else {
    s.context.block_depth = 41
    s.context.brace_lists = checked_late()?
  }
  Ok(1)
}
let source = model.Source(id: model.FileId(7), name: "ownership.ts", text: "identifier")
var marked = scanner.first(source)
marked.context.block_depth = 19
marked.context.brace_lists = 23
marked.context.scopes = [2, 7]
marked.context.function_scope = [2]
marked.context.arrow_parameters = true
marked.context.async_context = 2
marked.context.yield_context = 2
marked.context.bound += ["retained"]
marked.context.bindings += [scanner.ScopedBinding(name: "bound", scopes: [0, 7])]
marked.context.type_params += ["T"]
marked.context.declared_types = {Existing: true}
marked.context.record_sites = true
marked.context.ambient_recording = true
let diag = model.Diagnostic(category: .Syntax, code: "TS1005", message: "synthetic", file: source.id, span: model.Span(start: 0, end: 1))
marked.diagnostics = [diag]
marked.deferred = [diag]
marked.directives = [model.Directive(.Ignore, model.Span(start: 0, end: 1))]
let before = marked
let retained_context = marked.context
let a = seq_transition(marked, false, 1, 1)
let b = batch_transition(marked, false, 1, 1)
assert a == b and a.context.arrow_parameters == false and a.context.async_context == 1 and a.context.yield_context == 1
assert seq_transition(marked, true, 2, 2) == marked
assert batch_transition(marked, true, 2, 2) == marked
let restored = batch_restore(b, 3, 5, [1, 2], [1])
assert restored == seq_restore(a, 3, 5, [1, 2], [1])
assert restored.context.block_depth == 3 and restored.context.brace_lists == 5
assert restored.context.scopes == [1, 2] and restored.context.function_scope == [1]
assert restored.context.bindings == marked.context.bindings and restored.context.bound == marked.context.bound
assert restored.context.declared_types == marked.context.declared_types and restored.context.record_sites and restored.context.ambient_recording
assert restored.diagnostics == marked.diagnostics and restored.deferred == marked.deferred and restored.directives == marked.directives
assert marked == before and marked.context == retained_context
let wide = {...marked, context: {...marked.context, extra_marker: 77}}
let typed: scanner.Cursor = wide
let wide_a: Any = seq_restore(typed, 3, 5, [1, 2], [1])
let wide_b: Any = batch_restore(typed, 3, 5, [1, 2], [1])
assert wide_a == wide_b
assert wide_a.require(ExtraContextMarker)?.context.extra_marker == 77
assert wide_b.require(ExtraContextMarker)?.context.extra_marker == 77
let log = retained_middle(marked)
assert log.middle.context.block_depth == 41 and log.middle.context.brace_lists == 23
assert log.final.context.block_depth == 41 and log.final.context.brace_lists == 43
assert marked == before
let seq_error = fail_after_first(marked, false)
assert seq_error is Err(_)
let batch_error = fail_after_first(marked, true)
assert batch_error is Err(_)
assert marked == before
print "context batch controls ok"
