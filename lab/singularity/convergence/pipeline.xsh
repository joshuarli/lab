##! Narrow source-to-typed-bytecode pipeline. It never evaluates source text.
use control_parser
use lexer
use parser

## Type-checked instruction carrying only a numeric argument or typed opcode.
export type Instruction = {op: Str, arg: Int, data: List[Int]}
## Function bytecode with fixed parameter signature, slots and return type.
export type Compiled = {name: Str, params: List[Str], return_type: Str, slots: Int, slot_types: List[Str], code: List[Instruction]}
## Whole compile result; a refusal carries no executable instructions.
export type Program = {admitted: Bool, reason: Str, functions: List[Compiled]}
## Typed runtime value for the closed subset, including nominal checked Result[Int].
export type Value = {kind: Str, integer: Int, boolean: Bool, data: List[Int], present: Bool}
## Execution result with explicit semantic error class, no partial output.
export type Execution = {ok: Bool, error: Str, value: Value}

type Local = {name: Str, kind: Str, mutable: Bool, slot: Int}
type Expr = {ok: Bool, reason: Str, next: Int, kind: Str, code: List[Instruction]}
const max_int = 9223372036854775807
const min_int = 0 - max_int - 1
const max_steps = 4096

pure instruction(op: Str, arg = 0, data: List[Int] = []) -> Instruction { Instruction(op:, arg:, data:) }
pure expr_fail(reason: Str, at: Int) -> Expr { Expr(ok: false, reason:, next: at, kind: "", code: []) }
pure expr_ok(next: Int, kind: Str, code: List[Instruction]) -> Expr { Expr(ok: true, reason: "", next:, kind:, code:) }
pure refused(reason: Str) -> Program { Program(false, reason, []) }
pure int_value(i: Int) -> Value { Value(kind: "Int", integer: i, boolean: false, data: [], present: false) }
pure bool_value(b: Bool) -> Value { Value(kind: "Bool", integer: 0, boolean: b, data: [], present: false) }
pure bytes_value(data: List[Int]) -> Value { Value(kind: "Bytes", integer: 0, boolean: false, data:, present: false) }
pure list_value(data: List[Int]) -> Value { Value(kind: "List[Int]", integer: 0, boolean: false, data:, present: false) }
pure wide_value(data: List[Int], overflow: Bool) -> Value { Value(kind: "WideSum", integer: 0, boolean: overflow, data:, present: false) }
pure optional_int(value: Int, present: Bool) -> Value { Value(kind: "OptionalInt", integer: value, boolean: false, data: [], present:) }
pure tar_error(data: List[Int]) -> Value { Value(kind: "TarError.Invalid", integer: 0, boolean: false, data:, present: false) }
pure result_ok(value: Int) -> Value { Value(kind: "Result[Int]", integer: value, boolean: false, data: [], present: true) }
pure result_err(data: List[Int]) -> Value { Value(kind: "Result[Int]", integer: 0, boolean: false, data:, present: false) }
pure success(value: Value) -> Execution { Execution(true, "", value) }
pure failure(error: Str) -> Execution { Execution(false, error, int_value(0)) }

pure local_index(name: Str, locals: List[Local]) -> Int {
  for offset in range(locals.len()) { let i = locals.len() - 1 - offset; return i when locals[i].name == name }
  -1
}

pure function_index(name: Str, functions: List[Compiled]) -> Int {
  for i in range(functions.len()) { return i when functions[i].name == name }
  -1
}

pure expression(nodes: List[parser.Node], at: Int, locals: List[Local], functions: List[Compiled]) -> Expr {
  return expr_fail("tree", at) when at >= nodes.len()
  let node = nodes[at]
  if node.kind == "list" {
    return expr_fail("list-limit", at) when node.arity > 1024
    var next = at + 1
    var code: List[Instruction] = []
    for _ in range(node.arity) {
      let item = expression(nodes, next, locals, functions)
      return item unless item.ok
      return expr_fail("list-element-type", at) unless item.kind == "Int"
      next = item.next
      code += item.code
    }
    return expr_ok(next, "List[Int]", code + [instruction("list-build", node.arity)])
  }
  if node.kind == "wide-record" {
    let value = expression(nodes, at + 1, locals, functions)
    return value unless value.ok
    let overflow = expression(nodes, value.next, locals, functions)
    return overflow unless overflow.ok
    return expr_fail("record-field-type", at) unless value.kind == "List[Int]" and overflow.kind == "Bool"
    return expr_ok(overflow.next, "WideSum", value.code + overflow.code + [instruction("wide-record")])
  }
  if node.kind == "tar-invalid" {
    let scanned = lexer.lex_flat(node.text)
    return expr_fail("error-literal", at) unless scanned.admitted and scanned.diagnostics.is_empty() and scanned.decoded.len() == 1
    let raw = bytes.from_text(scanned.decoded[0].text)
    return expr_fail("error-literal-limit", at) when raw.len() > 1024
    let data = [raw.byte_at(i) ?? 0 for i in range(raw.len())]
    return expr_ok(at + 1, "TarError.Invalid", [instruction("tar-invalid", data:)])
  }
  if node.kind == "bytes" {
    let scanned = lexer.lex_flat(node.text)
    return expr_fail("byte-literal", at) unless scanned.admitted and scanned.diagnostics.is_empty() and scanned.decoded_bytes.len() == 1
    let data = scanned.decoded_bytes[0].data
    return expr_fail("byte-literal-limit", at) when data.len() > 1024
    return expr_ok(at + 1, "Bytes", [instruction("bytes", data:)])
  }
  if node.kind == "atom" {
    if node.text in ["true", "false"] { return expr_ok(at + 1, "Bool", [instruction("bool", if node.text == "true" { 1 } else { 0 })]) }
    let loc = local_index(node.text, locals)
    return expr_ok(at + 1, locals[loc].kind, [instruction("load", locals[loc].slot)]) when loc >= 0
    let first = node.text.byte_at(0) ?? -1
    return expr_fail("unknown-name", at) when first < 48 or first > 57
    guard let value = node.text.parse_int() else { return expr_fail("integer-literal", at) }
    return expr_ok(at + 1, "Int", [instruction("int", value)])
  }
  if node.kind == "call" {
    return expr_fail("call-tree", at) when at + 1 >= nodes.len() or nodes[at + 1].kind != "atom"
    let name = nodes[at + 1].text
    if name in ["Ok", "Err"] {
      return expr_fail("result-arity", at) unless node.arity == 2
      let argument = expression(nodes, at + 2, locals, functions)
      return argument unless argument.ok
      return expr_fail("result-payload-type", at) unless argument.kind == (if name == "Ok" { "Int" } else { "TarError.Invalid" })
      return expr_ok(argument.next, "Result[Int]", argument.code + [instruction(if name == "Ok" { "result-ok" } else { "result-err" })])
    }
    let index = function_index(name, functions)
    return expr_fail("unknown-or-forward-call", at) when index < 0
    let fn = functions[index]
    return expr_fail("arity", at) when node.arity != fn.params.len() + 1
    var next = at + 2
    var code: List[Instruction] = []
    for kind in fn.params {
      let value = expression(nodes, next, locals, functions)
      return value unless value.ok
      return expr_fail("argument-type", at) unless value.kind == kind
      next = value.next
      code += value.code
    }
    return expr_ok(next, fn.return_type, code + [instruction("call", index)])
  }
  let left = expression(nodes, at + 1, locals, functions)
  return left unless left.ok
  return left when node.kind == "group"
  if node.kind == "result-try" {
    return expr_fail("result-try-type", at) unless left.kind == "Result[Int]"
    return expr_ok(left.next, "Int", left.code + [instruction("result-try")])
  }
  if node.kind == "result-status" {
    return expr_fail("result-status-type", at) unless left.kind == "Result[Int]"
    return expr_ok(left.next, "Bool", left.code + [instruction(if node.text == "Ok" { "result-is-ok" } else { "result-is-err" })])
  }
  if node.kind == "index" {
    return expr_fail("list-receiver", at) unless left.kind == "List[Int]"
    let index = expression(nodes, left.next, locals, functions)
    return index unless index.ok
    return expr_fail("list-index-type", at) unless index.kind == "Int"
    if node.text == "from-end" and nodes[at + 1].kind == "list" {
      let magnitude = nodes[left.next + 1].text.parse_int() ?? 0
      return expr_fail("literal-index-out-of-range", at) when magnitude > nodes[at + 1].arity
    }
    return expr_ok(index.next, "Int", left.code + index.code + [instruction(if node.text == "from-end" { "list-index-end" } else { "list-index" })])
  }
  if node.kind == "field" {
    return expr_fail("record-receiver", at) unless left.kind == "WideSum"
    return expr_ok(left.next, if node.text == "value" { "List[Int]" } else { "Bool" }, left.code + [instruction(if node.text == "value" { "field-value" } else { "field-overflow" })])
  }
  if node.kind == "method" {
    return expr_fail("method-receiver", at) unless left.kind in ["Bytes", "List[Int]"]
    if node.text == "len" {
      return expr_fail("method-arity", at) unless node.arity == 1
      return expr_ok(left.next, "Int", left.code + [instruction(if left.kind == "Bytes" { "byte-len" } else { "list-len" })])
    }
    return expr_fail("method-arity", at) unless node.text == "byte_at" and node.arity == 2 and left.kind == "Bytes"
    let index = expression(nodes, left.next, locals, functions)
    return index unless index.ok
    return expr_fail("byte-index-type", at) unless index.kind == "Int"
    return expr_ok(index.next, "OptionalInt", left.code + index.code + [instruction("byte-at")])
  }
  if node.kind == "unary" {
    return expr_fail("unary-type", at) unless (node.text == "-" and left.kind == "Int") or (node.text == "!" and left.kind == "Bool")
    return expr_ok(left.next, left.kind, left.code + [instruction(if node.text == "-" { "neg" } else { "not" })])
  }
  return expr_fail("unknown-node", at) unless node.kind == "binary"
  let right = expression(nodes, left.next, locals, functions)
  return right unless right.ok
  let op = node.text
  if op == "??" {
    return expr_fail("fallback-type", at) unless left.kind == "OptionalInt" and right.kind == "Int"
    return expr_ok(right.next, "Int", left.code + [instruction("fallback-skip", right.code.len() + 1)] + right.code)
  }
  if op in ["and", "or"] {
    return expr_fail("logical-type", at) unless left.kind == "Bool" and right.kind == "Bool"
    return expr_ok(right.next, "Bool", left.code + [instruction(op + "-skip", right.code.len() + 1)] + right.code)
  }
  if op in ["+", "-", "*", "/", "%", "<", "<=", ">", ">="] {
    return expr_fail("integer-type", at) unless left.kind == "Int" and right.kind == "Int"
    let result = if op in ["+", "-", "*", "/", "%"] { "Int" } else { "Bool" }
    return expr_ok(right.next, result, left.code + right.code + [instruction(op)])
  }
  if op in ["==", "!="] {
    return expr_fail("equality-type", at) unless left.kind == right.kind and left.kind in ["Int", "Bool"]
    return expr_ok(right.next, "Bool", left.code + right.code + [instruction(op)])
  }
  expr_fail("operator", at)
}

type Lowered = {ok: Bool, reason: Str, function: Compiled?}
type LowerBlock = {ok: Bool, reason: Str, terminal: Bool, slot_types: List[Str], code: List[Instruction]}

pure lower_fail(reason: Str) -> Lowered { Lowered(false, reason, null) }
pure block_fail(reason: Str) -> LowerBlock { LowerBlock(ok: false, reason:, terminal: false, slot_types: [], code: []) }

# Resolve only immediate loop body exits; nested loops resolve their own break markers.
pure resolve_break(code: List[Instruction], suffix: Int) -> List[Instruction] {
  [if code[i].op == "break-placeholder" { instruction("jump", code.len() + suffix - i) } else { code[i] } for i in range(code.len())]
}

pure lower_block(nodes: List[control_parser.Node], inherited: List[Local], initial_types: List[Str], functions: List[Compiled], return_type: Str, top: Bool) -> LowerBlock {
  var locals = inherited
  var slot_types = initial_types
  let scope_start = if top { 0 } else { inherited.len() }
  var code: List[Instruction] = []
  var terminal = false
  var at = 0
  while at < nodes.len() {
    return block_fail("unreachable-statement") when terminal
    let row = nodes[at]
    let stmt = row.value
    let next = at + 1 + row.first_count + row.second_count
    return block_fail("statement-tree") when next > nodes.len()
    let last = next == nodes.len()
    let value = expression(stmt.tree, 0, locals, functions)
    return block_fail(value.reason) unless value.ok
    return block_fail("partial-expression") unless value.next == stmt.tree.len()
    if stmt.kind == "break-when" {
      return block_fail("break-type") unless value.kind == "Bool"
      code += value.code + [instruction("jump-false-pop", 2), instruction("break-placeholder")]
    } else if stmt.kind == "for" {
      return block_fail("range-type") unless value.kind == "Int"
      let bound = slot_types.len()
      let index = bound + 1
      slot_types += ["Int", "Int"]
      let binding = Local(name: stmt.target, kind: "Int", mutable: false, slot: index)
      let body = lower_block(nodes[at + 1..next], locals + [binding], slot_types, functions, return_type, false)
      return body unless body.ok
      slot_types = body.slot_types
      code += value.code
      code += [instruction("store", bound), instruction("int", 0), instruction("store", index)]
      let condition = [instruction("load", index), instruction("load", bound), instruction("!=")]
      let step = if body.terminal { [] } else { [instruction("load", index), instruction("load", bound), instruction("range-step"), instruction("store", index)] }
      code += condition
      code += [instruction("jump-false-pop", body.code.len() + step.len() + (if body.terminal { 1 } else { 2 }))]
      code += resolve_break(body.code, step.len() + (if body.terminal { 0 } else { 1 }))
      code += step
      if !body.terminal { code += [instruction("jump", 0 - condition.len() - body.code.len() - step.len() - 1)] }
    } else if stmt.kind in ["if", "while"] {
      return block_fail("condition-type") unless value.kind == "Bool"
      let yes = lower_block(nodes[at + 1..at + 1 + row.first_count], locals, slot_types, functions, return_type, false)
      return yes unless yes.ok
      slot_types = yes.slot_types
      if stmt.kind == "if" {
        let no = lower_block(nodes[at + 1 + row.first_count..next], locals, slot_types, functions, return_type, false)
        return no unless no.ok
        slot_types = no.slot_types
        let skip = row.has_else and !yes.terminal
        code += value.code
        code += [instruction("jump-false-pop", yes.code.len() + (if skip { 2 } else { 1 }))]
        code += yes.code
        if skip { code += [instruction("jump", no.code.len() + 1)] }
        code += no.code
        terminal = row.has_else and yes.terminal and no.terminal
      } else {
        code += value.code
        code += [instruction("jump-false-pop", yes.code.len() + (if yes.terminal { 1 } else { 2 }))]
        code += resolve_break(yes.code, if yes.terminal { 0 } else { 1 })
        if !yes.terminal { code += [instruction("jump", 0 - value.code.len() - yes.code.len() - 1)] }
      }
    } else if stmt.kind in ["let", "var"] {
      return block_fail("duplicate-local") when local_index(stmt.target, locals[scope_start..]) >= 0
      let slot = slot_types.len()
      slot_types += [value.kind]
      locals += [Local(name: stmt.target, kind: value.kind, mutable: stmt.kind == "var", slot:)]
      code += value.code
      code += [instruction("store", slot)]
    } else if stmt.kind == "index-assign" {
      let local = local_index(stmt.target, locals)
      return block_fail("unknown-assignment") when local < 0
      let binding = locals[local]
      return block_fail("immutable-assignment") unless binding.mutable
      return block_fail("indexed-assignment-type") unless binding.kind == "List[Int]" and value.kind == "Int"
      let index = expression(row.index_tree, 0, locals, functions)
      return block_fail("index-type") unless index.ok and index.kind == "Int" and index.next == row.index_tree.len()
      code += [instruction("load", binding.slot)] + index.code + value.code + [instruction("list-set"), instruction("store", binding.slot)]
    } else if stmt.kind == "assign" {
      let local = local_index(stmt.target, locals)
      return block_fail("unknown-assignment") when local < 0
      let binding = locals[local]
      return block_fail("immutable-assignment") unless binding.mutable
      return block_fail("assignment-type") unless binding.kind == value.kind
      if stmt.op == "=" {
        code += value.code
        code += [instruction("store", binding.slot)]
      } else if stmt.op == "+=" and value.kind == "List[Int]" {
        code += [instruction("load", binding.slot)] + value.code + [instruction("list-concat"), instruction("store", binding.slot)]
      } else {
        return block_fail("compound-type") unless value.kind == "Int" and stmt.op in ["+=", "-=", "*=", "/=", "%="]
        code += [instruction("load", binding.slot)] + value.code + [instruction(stmt.op.byte_slice(0, 1)), instruction("store", binding.slot)]
      }
    } else if stmt.kind == "return" or (top and last and stmt.kind == "expr") {
      return block_fail("return-type") unless value.kind == return_type
      code += value.code
      code += [instruction("return")]
      terminal = true
    } else {
      return block_fail("nonterminal-expression")
    }
    at = next
  }
  LowerBlock(ok: true, reason: "", terminal:, slot_types:, code:)
}

pure lower(decl: control_parser.Function, functions: List[Compiled]) -> Lowered {
  let head = decl.header
  return lower_fail("declaration-kind") unless head.kind == "pure"
  return lower_fail("return-type") unless head.return_type in ["Int", "Bool", "List[Int]", "WideSum", "Result[Int]"]
  return lower_fail("duplicate-function") when function_index(head.name, functions) >= 0
  var locals: List[Local] = []
  for p in head.params {
    return lower_fail("parameter-type") unless p.type_name in ["Int", "Bool", "Bytes", "List[Int]", "WideSum", "Result[Int]"]
    return lower_fail("duplicate-parameter") when local_index(p.name, locals) >= 0
    locals += [Local(name: p.name, kind: p.type_name, mutable: false, slot: locals.len())]
  }
  let params = [p.type_name for p in head.params]
  let block = lower_block(decl.nodes, locals, params, functions, head.return_type, true)
  return lower_fail(block.reason) unless block.ok
  return lower_fail("missing-terminal") unless block.terminal
  Lowered(true, "", Compiled(name: head.name, params:, return_type: head.return_type, slots: block.slot_types.len(), slot_types: block.slot_types, code: block.code))
}

# Verify compiler-produced bytecode via a typed stack worklist. Every reachable
# target has one exact stack signature; branches and loop joins agree.
type Trace = {at: Int, stack: List[Str]}
type Seen = {visited: Bool, stack: List[Str]}

pure valid_type(kind: Str) -> Bool { kind in ["Int", "Bool", "Bytes", "OptionalInt", "List[Int]", "WideSum", "Result[Int]", "TarError.Invalid"] }

pure verify_function(fn: Compiled, earlier: List[Compiled]) -> Bool {
  let limit = fn.code.len()
  return false when limit == 0 or fn.slots != fn.slot_types.len() or fn.params.len() > fn.slots
  return false unless fn.slot_types[..fn.params.len()] == fn.params and valid_type(fn.return_type)
  for kind in fn.slot_types { return false unless valid_type(kind) }
  for i in range(limit) {
    let row = fn.code[i]
    if row.op in ["jump", "jump-false-pop", "and-skip", "or-skip", "fallback-skip"] {
      return false when row.arg <= 0 - limit or row.arg >= limit or i + row.arg < 0 or i + row.arg >= limit
    }
  }
  var seen = [Seen(false, []) for _ in range(limit)]
  var pending = [Trace(0, [])]
  var cursor = 0
  var saw_return = false
  while cursor < pending.len() {
    let trace = pending[cursor]
    cursor += 1
    let at = trace.at
    var stack = trace.stack
    let n = stack.len()
    return false when at < 0 or at >= limit
    if seen[at].visited {
      return false unless seen[at].stack == stack
      continue
    }
    seen[at] = Seen(true, stack)
    let row = fn.code[at]
    let op = row.op
    if op == "tar-invalid" {
      return false when row.data.len() > 1024
      guard let raw = bytes.from_ints(row.data) else { return false }
      return false when raw.utf8() is Err(_)
      stack += ["TarError.Invalid"]
    } else if op in ["result-ok", "result-err"] {
      return false when n < 1 or stack[-1] != (if op == "result-ok" { "Int" } else { "TarError.Invalid" })
      stack[n - 1] = "Result[Int]"
    } else if op in ["result-is-ok", "result-is-err", "result-try"] {
      return false when n < 1 or stack[-1] != "Result[Int]"
      return false when op == "result-try" and fn.return_type != "Result[Int]"
      # Error edge exits this frame with the same Result; continuation gets Int.
      stack[n - 1] = if op == "result-try" { "Int" } else { "Bool" }
    } else if op == "list-build" {
      return false when row.arg < 0 or row.arg > 1024 or row.arg > n
      return false unless stack[n - row.arg..] == ["Int" for _ in range(row.arg)]
      stack = [@stack[..n - row.arg], "List[Int]"]
    } else if op == "list-len" {
      return false when n < 1 or stack[-1] != "List[Int]"
      stack[n - 1] = "Int"
    } else if op in ["list-index", "list-index-end"] {
      return false when n < 2 or stack[n - 2..] != ["List[Int]", "Int"]
      stack = [@stack[..n - 2], "Int"]
    } else if op == "list-set" {
      return false when n < 3 or stack[n - 3..] != ["List[Int]", "Int", "Int"]
      stack = [@stack[..n - 3], "List[Int]"]
    } else if op == "list-concat" {
      return false when n < 2 or stack[n - 2..] != ["List[Int]", "List[Int]"]
      stack = [@stack[..n - 2], "List[Int]"]
    } else if op == "wide-record" {
      return false when n < 2 or stack[n - 2..] != ["List[Int]", "Bool"]
      stack = [@stack[..n - 2], "WideSum"]
    } else if op in ["field-value", "field-overflow"] {
      return false when n < 1 or stack[-1] != "WideSum"
      stack[n - 1] = if op == "field-value" { "List[Int]" } else { "Bool" }
    } else if op == "range-step" {
      return false when n < 2 or stack[n - 2..] != ["Int", "Int"]
      stack = [@stack[..n - 2], "Int"]
    } else if op == "bytes" {
      return false when row.data.len() > 1024
      for b in row.data { return false when b < 0 or b > 255 }
      stack += ["Bytes"]
    } else if op == "byte-len" {
      return false when n < 1 or stack[-1] != "Bytes"
      stack[n - 1] = "Int"
    } else if op == "byte-at" {
      return false when n < 2 or stack[n - 2..] != ["Bytes", "Int"]
      stack = [@stack[..n - 2], "OptionalInt"]
    } else if op == "fallback-skip" {
      return false when n < 1 or stack[-1] != "OptionalInt"
      let alternative = [@stack[..n - 1], "Int"]
      pending += [Trace(at + row.arg, alternative)]
      stack = stack[..n - 1]
    } else if op == "int" { stack += ["Int"] } else if op == "bool" {
      return false when row.arg not in [0, 1]
      stack += ["Bool"]
    } else if op in ["load", "store"] {
      return false when row.arg < 0 or row.arg >= fn.slot_types.len()
      let kind = fn.slot_types[row.arg]
      if op == "load" { stack += [kind] } else {
        return false when n < 1 or stack[-1] != kind
        stack = stack[..n - 1]
      }
    } else if op == "return" {
      return false unless stack == [fn.return_type]
      saw_return = true
      continue
    } else if op == "call" {
      return false when row.arg < 0 or row.arg >= earlier.len()
      let target = earlier[row.arg]
      let arg_count = target.params.len()
      return false when n < arg_count or stack[n - arg_count..] != target.params
      stack = [@stack[..n - arg_count], target.return_type]
    } else if op in ["and-skip", "or-skip", "jump-false-pop"] {
      return false when n < 1 or stack[-1] != "Bool"
      let alternative = if op == "jump-false-pop" { stack[..n - 1] } else { stack }
      pending += [Trace(at + row.arg, alternative)]
      stack = stack[..n - 1]
    } else if op == "jump" {
      pending += [Trace(at + row.arg, stack)]
      continue
    } else if op in ["neg", "not"] {
      let kind = if op == "neg" { "Int" } else { "Bool" }
      return false when n < 1 or stack[-1] != kind
    } else if op in ["==", "!="] {
      return false when n < 2 or stack[n - 2] != stack[n - 1] or stack[n - 1] not in ["Int", "Bool"]
      stack = [@stack[..n - 2], "Bool"]
    } else if op in ["+", "-", "*", "/", "%", "<", "<=", ">", ">="] {
      return false when n < 2 or stack[n - 2..] != ["Int", "Int"]
      let out = if op in ["+", "-", "*", "/", "%"] { "Int" } else { "Bool" }
      stack = [@stack[..n - 2], out]
    } else { return false }
    pending += [Trace(at + 1, stack)]
  }
  saw_return
}

## Check typed stack joins, targets and call signatures on our compiler IR.
export pure verify_program(program: Program) -> Bool {
  return false unless program.admitted and !program.functions.is_empty()
  for i in range(program.functions.len()) {
    return false unless verify_function(program.functions[i], program.functions[..i])
  }
  true
}
## Compile the complete source program, including its fixed one-line scalar entry.
export pure compile(source: Str) -> Program {
  return refused("source-limit") when source.byte_len() > 8192
  let scan = lexer.lex_flat(source)
  return refused("lexical") unless scan.admitted and scan.diagnostics.is_empty()
  let tokens = [t for t in scan.tokens if t.tag != 53]
  let n = tokens.len()
  var at = 0
  var schema = false
  var error_schema = false
  if n > 0 and tokens[0].lexeme == "error" {
    let expected = ["error", "TarError", "=", "Invalid"]
    return refused("error-schema") when n <= expected.len() or [t.lexeme for t in tokens[..expected.len()]] != expected or tokens[expected.len()].tag != 15
    error_schema = true
    at = expected.len() + 1
  }
  if n > 0 and tokens[0].lexeme == "type" {
    let expected = ["type", "WideSum", "=", "{", "value", ":", "List", "[", "Int", "]", ",", "overflow", ":", "Bool", "}"]
    return refused("record-schema") when n < expected.len() or [t.lexeme for t in tokens[..expected.len()]] != expected
    schema = true
    at = expected.len()
  }
  var functions: List[Compiled] = []
  while at < n {
    if tokens[at].tag in [14, 15] { at += 1; continue }
    break when tokens[at].lexeme != "pure"
    let start = tokens[at].start
    var depth = 0
    var opened = false
    var end = -1
    for i in range(at, n) {
      if tokens[i].lexeme == "{" { depth += 1; opened = true }
      if tokens[i].lexeme == "}" {
        depth -= 1
        if opened and depth == 0 { end = i; break }
      }
    }
    return refused("declaration-boundary") when end < at
    let parsed = control_parser.parse(source.byte_slice(start, tokens[end].end - start))
    guard let decl = parsed.declaration else { return refused("frontend:" + parsed.reason) }
    let lowered = lower(decl, functions)
    guard let fn = lowered.function else { return refused(lowered.reason) }
    return refused("record-schema-required") when !schema and (fn.return_type == "WideSum" or "WideSum" in fn.params or "WideSum" in fn.slot_types or ![i for i in fn.code if i.op == "wide-record"].is_empty())
    return refused("error-schema-required") when !error_schema and (fn.return_type == "Result[Int]" or "Result[Int]" in fn.params or "Result[Int]" in fn.slot_types or "TarError.Invalid" in fn.slot_types or ![i for i in fn.code if i.op in ["tar-invalid", "result-ok", "result-err", "result-try", "result-is-ok", "result-is-err"]].is_empty())
    functions += [fn]
    return refused("function-limit") when functions.len() > 16
    at = end + 1
  }
  return refused("entry") when functions.is_empty() or at + 3 >= n
  let entry = functions[-1]
  let aggregate = entry.return_type in ["List[Int]", "WideSum"]
  let checked = entry.return_type == "Result[Int]"
  let expected = if checked { ["match", "main", "(", ")", "{", "Ok", "(", "value", ")", "=>", "print", "(", "json", ".", "encode", "(", "{", "ok", ":", "true", ",", "value", ":", "value", "}", ")", "?", ")", ";", "Err", "(", "error", ")", "=>", "print", "(", "json", ".", "encode", "(", "{", "ok", ":", "false", ",", "nominal", ":", "error", "is", "TarError", ".", "Invalid", ",", "message", ":", "error", ".", "message", "}", ")", "?", ")", "}"] } else if aggregate { ["print", "(", "json", ".", "encode", "(", "main", "(", ")", ")", "?", ")"] } else { ["print", "main", "(", ")"] }
  return refused("entry") when at + expected.len() > n or [t.lexeme for t in tokens[at..at + expected.len()]] != expected
  return refused("entry-glue") when !aggregate and !checked and tokens[at + 1].end != tokens[at + 2].start
  at += expected.len()
  while at < n and tokens[at].tag in [14, 15] { at += 1 }
  return refused("trailing-source") unless at == n
  return refused("main-signature") unless entry.name == "main" and entry.params.is_empty()
  let program = Program(true, "", functions)
  return refused("invalid-ir") unless verify_program(program)
  program
}

# Explicit signed bounds make arithmetic failure an ordinary typed VM result,
# rather than allowing the XSH interpreter running the VM to throw.
pure arithmetic(op: Str, a: Int, b: Int) -> Execution {
  if op == "+" {
    return failure("integer-overflow") when (b > 0 and a > max_int - b) or (b < 0 and a < min_int - b)
    return success(int_value(a + b))
  }
  if op == "-" {
    return failure("integer-overflow") when (b > 0 and a < min_int + b) or (b < 0 and a > max_int + b)
    return success(int_value(a - b))
  }
  if op == "*" {
    return success(int_value(0)) when a == 0 or b == 0
    if a > 0 {
      return failure("integer-overflow") when (b > 0 and a > max_int / b) or (b < 0 and b < min_int / a)
    } else {
      return failure("integer-overflow") when (b > 0 and a < min_int / b) or (b < 0 and a < max_int / b)
    }
    return success(int_value(a * b))
  }
  if op in ["/", "%"] {
    return failure("division-by-zero") when b == 0
    return failure("integer-overflow") when a == min_int and b == -1
    return success(int_value(if op == "/" { a / b } else { a % b }))
  }
  failure("internal-operator")
}

pure binary(op: Str, left: Value, right: Value) -> Execution {
  return success(bool_value(left == right)) when op == "=="
  return success(bool_value(left != right)) when op == "!="
  let a = left.integer
  let b = right.integer
  return success(bool_value(a < b)) when op == "<"
  return success(bool_value(a <= b)) when op == "<="
  return success(bool_value(a > b)) when op == ">"
  return success(bool_value(a >= b)) when op == ">="
  arithmetic(op, a, b)
}


## Finite initialized-slot facts attached to the exact typed function CFG.
export type InitRow = {reached: Bool, initialized: List[Bool]}
## One finite per-PC certificate for every function in source order.
export type InitCertificate = {functions: List[List[InitRow]]}

pure successors(fn: Compiled, at: Int) -> List[Int] {
  let row = fn.code[at]
  return [] when row.op == "return"
  # result-try has a checked success successor and a terminal Err return
  # from this frame, not a hidden local handler. Only success continues.
  return [at + row.arg] when row.op == "jump"
  return [at + 1, at + row.arg] when row.op in ["jump-false-pop", "and-skip", "or-skip", "fallback-skip"]
  [at + 1]
}

# Independent reachability; never trust certificate-provided reach bits.
pure all_reachable(fn: Compiled) -> Bool {
  return false when fn.code.is_empty()
  var seen: List[Bool] = [false for _ in range(fn.code.len())]
  var work: List[Int] = [0]
  seen[0] = true
  var at = 0
  while at < work.len() {
    let pc = work[at]
    at += 1
    for target in successors(fn, pc) {
      return false when target < 0 or target >= fn.code.len()
      if !seen[target] { seen[target] = true; work += [target] }
    }
  }
  work.len() == fn.code.len()
}

pure after_init(fn: Compiled, at: Int, before: List[Bool]) -> List[Bool] {
  var next = before
  if fn.code[at].op == "store" { next[fn.code[at].arg] = true }
  next
}

pure derive_init(fn: Compiled) -> List[InitRow] {
  var rows: List[InitRow] = [InitRow(false, []) for _ in range(fn.code.len())]
  rows[0] = InitRow(true, [i < fn.params.len() for i in range(fn.slots)])
  var queue: List[Int] = [0]
  var cursor = 0
  while cursor < queue.len() {
    let at = queue[cursor]
    cursor += 1
    let post = after_init(fn, at, rows[at].initialized)
    for target in successors(fn, at) {
      let old = rows[target]
      let next: List[Bool] = if old.reached { [old.initialized[i] and post[i] for i in range(fn.slots)] } else { post }
      if !old.reached or next != old.initialized {
        rows[target] = InitRow(true, next)
        queue += [target]
      }
    }
  }
  rows
}

pure entry_abi(program: Program) -> Bool {
  program.admitted and program.reason == "" and !program.functions.is_empty() and program.functions[-1].name == "main" and program.functions[-1].params.is_empty() and program.functions[-1].return_type in ["Int", "Bool", "List[Int]", "WideSum", "Result[Int]"]
}

# Source-expressible ABI and canonical instruction channels. The old
# typed verifier remains unchanged; it deliberately does not authenticate
# unused operands or the full source-level call boundary.
pure authenticate_shape(program: Program) -> Bool {
  return false unless entry_abi(program) and verify_program(program)
  var names: List[Str] = []
  for fn in program.functions {
    return false when fn.name == "" or fn.name in names
    names += [fn.name]
    return false unless fn.return_type in ["Int", "Bool", "List[Int]", "WideSum", "Result[Int]"]
    for param in fn.params {
      return false unless param in ["Int", "Bool", "Bytes", "List[Int]", "WideSum", "Result[Int]"]
    }
    return false unless all_reachable(fn)
    for row in fn.code {
      if row.op not in ["int", "bool", "load", "store", "call", "list-build", "jump", "jump-false-pop", "and-skip", "or-skip", "fallback-skip"] {
        return false when row.arg != 0
      }
      if row.op not in ["bytes", "tar-invalid"] { return false unless row.data.is_empty() }
    }
  }
  true
}

## Construct facts, not authority: the consumer validates independently.
export pure generate_init(program: Program) -> InitCertificate? {
  return null unless authenticate_shape(program)
  InitCertificate([derive_init(fn) for fn in program.functions])
}

## Independent local inductive check of actual typed bytecode successors and loads.
export pure verify_init(program: Program, certificate: InitCertificate) -> Bool {
  return false unless authenticate_shape(program) and certificate.functions.len() == program.functions.len()
  for fi in range(program.functions.len()) {
    let fn = program.functions[fi]
    let rows = certificate.functions[fi]
    return false unless rows.len() == fn.code.len()
    return false unless rows[0].reached and rows[0].initialized.len() == fn.slots
    for i in range(fn.slots) { return false when rows[0].initialized[i] and i >= fn.params.len() }
    for at in range(rows.len()) {
      let row = rows[at]
      # No orphan/untyped dead sections hidden by the certificate.
      return false unless row.reached and row.initialized.len() == fn.slots
      let inst = fn.code[at]
      return false when inst.op == "load" and !row.initialized[inst.arg]
      let post = after_init(fn, at, row.initialized)
      for target in successors(fn, at) {
        return false when target < 0 or target >= rows.len()
        let succ = rows[target]
        return false unless succ.reached and succ.initialized.len() == fn.slots
        for i in range(fn.slots) { return false when succ.initialized[i] and !post[i] }
      }
    }
  }
  true
}

type SlotAddress = {kind: Str, column: Int}
type SlotLayout = {address: List[SlotAddress], ints: Int, bools: Int, aggregates: Int}

pure slot_layout(fn: Compiled) -> SlotLayout {
  var ints = 0
  var bools = 0
  var aggregates = 0
  var address: List[SlotAddress] = []
  for kind in fn.slot_types {
    if kind == "Int" { address += [SlotAddress(kind, ints)]; ints += 1 } else if kind == "Bool" { address += [SlotAddress(kind, bools)]; bools += 1 } else { address += [SlotAddress(kind, aggregates)]; aggregates += 1 }
  }
  SlotLayout(address:, ints:, bools:, aggregates:)
}

## Every arm has the same logical instructions and fuel; only frame storage differs.
export type FuelResult = {result: Execution, remaining: Int}
type Route = {banked: Bool, checked_loads: Bool, layouts: List[SlotLayout]}
pure boxed_route() -> Route { Route(banked: false, checked_loads: false, layouts: []) }


pure execute_function(functions: List[Compiled], index: Int, args: List[Value], fuel: Int, route: Route) -> FuelResult {
  let fn = functions[index]
  var slots: List[Value] = []
  if !route.banked { slots = args + [int_value(0) for _ in range(fn.slots - args.len())] }
  var int_slots: List[Int] = []
  var bool_slots: List[Bool] = []
  var aggregates: List[Value] = []
  var initialized: List[Bool] = []
  if route.banked {
    let layout = route.layouts[index]
    int_slots = [0 for _ in range(layout.ints)]
    bool_slots = [false for _ in range(layout.bools)]
    aggregates = [int_value(0) for _ in range(layout.aggregates)]
    if route.checked_loads { initialized = [i < args.len() for i in range(fn.slots)] }
    for i in range(args.len()) {
      let address = layout.address[i]
      if address.kind == "Int" { int_slots[address.column] = args[i].integer } else if address.kind == "Bool" { bool_slots[address.column] = args[i].boolean } else { aggregates[address.column] = args[i] }
    }
  }
  var stack: List[Value] = []
  var ip = 0
  var remaining = fuel
  while ip < fn.code.len() {
    return FuelResult(failure("step-limit"), 0) when remaining == 0
    remaining -= 1
    let inst = fn.code[ip]
    let op = inst.op
    let n = stack.len()
    if op == "tar-invalid" {
      stack += [tar_error(inst.data)]
    } else if op == "result-ok" {
      stack[n - 1] = result_ok(stack[n - 1].integer)
    } else if op == "result-err" {
      stack[n - 1] = result_err(stack[n - 1].data)
    } else if op == "result-try" {
      let result = stack[n - 1]
      return FuelResult(success(result), remaining) unless result.present
      stack[n - 1] = int_value(result.integer)
    } else if op in ["result-is-ok", "result-is-err"] {
      stack[n - 1] = bool_value(stack[n - 1].present == (op == "result-is-ok"))
    } else if op == "list-build" {
      let start = n - inst.arg
      let data = [v.integer for v in stack[start..]]
      stack = stack[..start] + [list_value(data)]
    } else if op == "list-len" {
      stack[n - 1] = int_value(stack[n - 1].data.len())
    } else if op in ["list-index", "list-index-end"] {
      let data = stack[n - 2].data
      let raw = stack[n - 1].integer
      let position = if op == "list-index-end" and raw < 0 { data.len() + raw } else { raw }
      return FuelResult(failure("index-out-of-range"), remaining) when position < 0 or position >= data.len()
      stack = stack[..n - 2] + [int_value(data[position])]
    } else if op == "list-set" {
      var data = stack[n - 3].data
      let position = stack[n - 2].integer
      return FuelResult(failure("index-out-of-range"), remaining) when position < 0 or position >= data.len()
      data[position] = stack[n - 1].integer
      stack = stack[..n - 3] + [list_value(data)]
    } else if op == "list-concat" {
      let data = stack[n - 2].data + stack[n - 1].data
      return FuelResult(failure("collection-limit"), remaining) when data.len() > 1024
      stack = stack[..n - 2] + [list_value(data)]
    } else if op == "wide-record" {
      stack = stack[..n - 2] + [wide_value(stack[n - 2].data, stack[n - 1].boolean)]
    } else if op == "field-value" {
      stack[n - 1] = list_value(stack[n - 1].data)
    } else if op == "field-overflow" {
      stack[n - 1] = bool_value(stack[n - 1].boolean)
    } else if op == "range-step" {
      let direction = if stack[n - 1].integer < 0 { -1 } else { 1 }
      let stepped = arithmetic("+", stack[n - 2].integer, direction)
      return FuelResult(stepped, remaining) unless stepped.ok
      stack = stack[..n - 2] + [stepped.value]
    } else if op == "bytes" { stack += [bytes_value(inst.data)] } else if op == "byte-len" {
      stack[n - 1] = int_value(stack[n - 1].data.len())
    } else if op == "byte-at" {
      let byte_index = stack[n - 1].integer
      let data = stack[n - 2].data
      let present = byte_index >= 0 and byte_index < data.len()
      let value = if present { optional_int(data[byte_index], true) } else { optional_int(0, false) }
      stack = stack[..n - 2] + [value]
    } else if op == "fallback-skip" {
      if stack[n - 1].present {
        stack[n - 1] = int_value(stack[n - 1].integer)
        ip += inst.arg
        continue
      }
      stack = stack[..n - 1]
    } else if op == "int" { stack += [int_value(inst.arg)] } else if op == "bool" { stack += [bool_value(inst.arg == 1)] } else if op == "load" {
      if route.banked {
        return FuelResult(failure("uninitialized-slot"), remaining) when route.checked_loads and !initialized[inst.arg]
        let address = route.layouts[index].address[inst.arg]
        let item = if address.kind == "Int" { int_value(int_slots[address.column]) } else if address.kind == "Bool" { bool_value(bool_slots[address.column]) } else { aggregates[address.column] }
        stack += [item]
      } else { stack += [slots[inst.arg]] }
    } else if op == "store" {
      if route.banked {
        let address = route.layouts[index].address[inst.arg]
        if address.kind == "Int" { int_slots[address.column] = stack[n - 1].integer } else if address.kind == "Bool" { bool_slots[address.column] = stack[n - 1].boolean } else { aggregates[address.column] = stack[n - 1] }
        if route.checked_loads { initialized[inst.arg] = true }
      } else { slots[inst.arg] = stack[n - 1] }
      stack = stack[..n - 1]
    } else if op == "return" { return FuelResult(success(stack[n - 1]), remaining) } else if op == "call" {
      let start = n - functions[inst.arg].params.len()
      let call = execute_function(functions, inst.arg, stack[start..], remaining, route)
      return call unless call.result.ok
      remaining = call.remaining
      stack = stack[..start] + [call.result.value]
    } else if op in ["and-skip", "or-skip"] {
      let b = stack[n - 1].boolean
      if (op == "and-skip" and !b) or (op == "or-skip" and b) { ip += inst.arg; continue }
      stack = stack[..n - 1]
    } else if op == "jump-false-pop" {
      let b = stack[n - 1].boolean
      stack = stack[..n - 1]
      if !b { ip += inst.arg; continue }
    } else if op == "jump" {
      ip += inst.arg
      continue
    } else if op == "neg" {
      let x = stack[n - 1].integer
      return FuelResult(failure("integer-overflow"), remaining) when x == min_int
      stack[n - 1] = int_value(-x)
    } else if op == "not" {
      stack[n - 1] = bool_value(!stack[n - 1].boolean)
    } else {
      let result = binary(op, stack[n - 2], stack[n - 1])
      return FuelResult(result, remaining) unless result.ok
      stack = stack[..n - 2] + [result.value]
    }
    ip += 1
  }
  FuelResult(failure("internal-no-return"), remaining)
}

## Execute only program IR produced and checked by the compiler, under a total step budget.
export pure execute(program: Program) -> Execution {
  return failure("not-compiled") unless program.admitted
  execute_function(program.functions, program.functions.len() - 1, [], max_steps, boxed_route()).result
}

# This capability is private and scoped to the same immutable Program
# value for the duration of one pure source batch; never deserialize it.
type PreparedMode = {route: Route?, error: Str}

pure rejected_mode(error: Str) -> PreparedMode { PreparedMode(null, error) }

pure prepare_mode(program: Program, mode: Str) -> PreparedMode {
  return rejected_mode("not-compiled") unless entry_abi(program)
  return rejected_mode("unknown-mode") unless mode in ["baseline", "cert", "banked", "combined"]
  if mode == "baseline" { return PreparedMode(boxed_route(), "") }
  if mode in ["cert", "combined"] {
    guard let certificate = generate_init(program) else { return rejected_mode("invalid-certificate") }
    return rejected_mode("invalid-certificate") unless verify_init(program, certificate)
  } else {
    return rejected_mode("invalid-ir") unless authenticate_shape(program)
  }
  let route = if mode == "cert" { boxed_route() } else {
    Route(banked: true, checked_loads: mode == "banked", layouts: [slot_layout(fn) for fn in program.functions])
  }
  PreparedMode(route, "")
}

pure run_prepared(program: Program, prepared: PreparedMode) -> FuelResult {
  guard let route = prepared.route else { return FuelResult(failure(prepared.error), max_steps) }
  # execute_function allocates fresh frame, stack and initialized state
  # and receives the same initial logical fuel on every invocation.
  execute_function(program.functions, program.functions.len() - 1, [], max_steps, route)
}

## Independently selectable source-bound arms. No external unverifiable route or certificate accepted.
export pure execute_mode(program: Program, mode: Str) -> FuelResult {
  run_prepared(program, prepare_mode(program, mode))
}

## Batch result carries only observations and declared shape, never a reusable authority.
export type BatchResult = {admitted: Bool, reason: Str, slots: Int, scalar_slots: Int, results: List[FuelResult]}

## Compile the same source once, authenticate once or each call.
## All route state is private to this pure call and every VM frame is fresh.
export pure execute_source_batch(source: Str, mode: Str, repetitions: Int, prepare_once: Bool) -> BatchResult {
  return BatchResult(admitted: false, reason: "repeat-limit", slots: 0, scalar_slots: 0, results: []) when repetitions < 1 or repetitions > 8
  let program = compile(source)
  var slots = 0
  var scalar_slots = 0
  for fn in program.functions {
    slots += fn.slots
    for kind in fn.slot_types { if kind in ["Int", "Bool"] { scalar_slots += 1 } }
  }
  var results: List[FuelResult] = []
  if prepare_once {
    let prepared = prepare_mode(program, mode)
    for _ in range(repetitions) { results += [run_prepared(program, prepared)] }
  } else {
    for _ in range(repetitions) { results += [execute_mode(program, mode)] }
  }
  BatchResult(admitted: program.admitted, reason: program.reason, slots:, scalar_slots:, results:)
}

## Render only scalar or fully typed aggregate entry results using a fixed adapter.
export pure render(value: Value) -> Result[Str, Error] {
  if value.kind == "Result[Int]" {
    return json.encode({ok: true, value: value.integer}) when value.present
    let message = bytes.from_ints(value.data)?.utf8()?
    return json.encode({ok: false, nominal: true, message: message})
  }
  return json.encode(value.data) when value.kind == "List[Int]"
  return json.encode({value: value.data, overflow: value.boolean}) when value.kind == "WideSum"
  Ok(if value.kind == "Bool" { f"{value.boolean}" } else { f"{value.integer}" })
}
