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
## Typed runtime value for the closed Int/Bool subset.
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
pure optional_int(value: Int, present: Bool) -> Value { Value(kind: "OptionalInt", integer: value, boolean: false, data: [], present:) }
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
    let index = function_index(nodes[at + 1].text, functions)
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
  if node.kind == "method" {
    return expr_fail("byte-receiver", at) unless left.kind == "Bytes"
    if node.text == "len" {
      return expr_fail("method-arity", at) unless node.arity == 1
      return expr_ok(left.next, "Int", left.code + [instruction("byte-len")])
    }
    return expr_fail("method-arity", at) unless node.text == "byte_at" and node.arity == 2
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
    if stmt.kind in ["if", "while"] {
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
        code += yes.code
        if !yes.terminal { code += [instruction("jump", 0 - value.code.len() - yes.code.len() - 1)] }
      }
    } else if stmt.kind in ["let", "var"] {
      return block_fail("duplicate-local") when local_index(stmt.target, locals[scope_start..]) >= 0
      let slot = slot_types.len()
      slot_types += [value.kind]
      locals += [Local(name: stmt.target, kind: value.kind, mutable: stmt.kind == "var", slot:)]
      code += value.code
      code += [instruction("store", slot)]
    } else if stmt.kind == "assign" {
      let local = local_index(stmt.target, locals)
      return block_fail("unknown-assignment") when local < 0
      let binding = locals[local]
      return block_fail("immutable-assignment") unless binding.mutable
      return block_fail("assignment-type") unless binding.kind == value.kind
      if stmt.op == "=" {
        code += value.code
        code += [instruction("store", binding.slot)]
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
  return lower_fail("return-type") unless head.return_type in ["Int", "Bool"]
  return lower_fail("duplicate-function") when function_index(head.name, functions) >= 0
  var locals: List[Local] = []
  for p in head.params {
    return lower_fail("parameter-type") unless p.type_name in ["Int", "Bool", "Bytes"]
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

pure valid_type(kind: Str) -> Bool { kind in ["Int", "Bool", "Bytes", "OptionalInt"] }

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
    if op == "bytes" {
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
    functions += [fn]
    return refused("function-limit") when functions.len() > 16
    at = end + 1
  }
  return refused("entry") when functions.is_empty() or at + 3 >= n
  return refused("entry") unless [t.lexeme for t in tokens[at..at + 4]] == ["print", "main", "(", ")"]
  return refused("entry") unless tokens[at + 1].end == tokens[at + 2].start
  at += 4
  while at < n and tokens[at].tag in [14, 15] { at += 1 }
  return refused("trailing-source") unless at == n
  let entry = functions[-1]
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


type FuelResult = {result: Execution, remaining: Int}

pure execute_function(functions: List[Compiled], index: Int, args: List[Value], fuel: Int) -> FuelResult {
  let fn = functions[index]
  var slots = args + [int_value(0) for _ in range(fn.slots - args.len())]
  var stack: List[Value] = []
  var ip = 0
  var remaining = fuel
  while ip < fn.code.len() {
    return FuelResult(failure("step-limit"), 0) when remaining == 0
    remaining -= 1
    let inst = fn.code[ip]
    let op = inst.op
    let n = stack.len()
    if op == "bytes" { stack += [bytes_value(inst.data)] } else if op == "byte-len" {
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
    } else if op == "int" { stack += [int_value(inst.arg)] } else if op == "bool" { stack += [bool_value(inst.arg == 1)] } else if op == "load" { stack += [slots[inst.arg]] } else if op == "store" { slots[inst.arg] = stack[n - 1]; stack = stack[..n - 1] } else if op == "return" { return FuelResult(success(stack[n - 1]), remaining) } else if op == "call" {
      let start = n - functions[inst.arg].params.len()
      let call = execute_function(functions, inst.arg, stack[start..], remaining)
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
  execute_function(program.functions, program.functions.len() - 1, [], max_steps).result
}
