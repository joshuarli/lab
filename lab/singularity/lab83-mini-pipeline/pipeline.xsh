##! Narrow source-to-typed-bytecode pipeline. It never evaluates source text.
use function_parser
use lexer
use parser

## Type-checked instruction carrying only a numeric argument or typed opcode.
export type Instruction = {op: Str, arg: Int}
## Function bytecode with fixed parameter signature, slots and return type.
export type Compiled = {name: Str, params: List[Str], return_type: Str, slots: Int, code: List[Instruction]}
## Whole compile result; a refusal carries no executable instructions.
export type Program = {admitted: Bool, reason: Str, functions: List[Compiled]}
## Typed runtime value for the closed Int/Bool subset.
export type Value = {kind: Str, integer: Int, boolean: Bool}
## Execution result with explicit semantic error class, no partial output.
export type Execution = {ok: Bool, error: Str, value: Value}

type Local = {name: Str, kind: Str, mutable: Bool}
type Expr = {ok: Bool, reason: Str, next: Int, kind: Str, code: List[Instruction]}
const max_int = 9223372036854775807
const min_int = 0 - max_int - 1

pure instruction(op: Str, arg = 0) -> Instruction { Instruction(op:, arg:) }
pure expr_fail(reason: Str, at: Int) -> Expr { Expr(ok: false, reason:, next: at, kind: "", code: []) }
pure expr_ok(next: Int, kind: Str, code: List[Instruction]) -> Expr { Expr(ok: true, reason: "", next:, kind:, code:) }
pure refused(reason: Str) -> Program { Program(false, reason, []) }
pure int_value(i: Int) -> Value { Value("Int", i, false) }
pure bool_value(b: Bool) -> Value { Value("Bool", 0, b) }
pure success(value: Value) -> Execution { Execution(true, "", value) }
pure failure(error: Str) -> Execution { Execution(false, error, int_value(0)) }

pure local_index(name: Str, locals: List[Local]) -> Int {
  for i in range(locals.len()) { return i when locals[i].name == name }
  -1
}

pure function_index(name: Str, functions: List[Compiled]) -> Int {
  for i in range(functions.len()) { return i when functions[i].name == name }
  -1
}

pure expression(nodes: List[parser.Node], at: Int, locals: List[Local], functions: List[Compiled]) -> Expr {
  return expr_fail("tree", at) when at >= nodes.len()
  let node = nodes[at]
  if node.kind == "atom" {
    if node.text in ["true", "false"] { return expr_ok(at + 1, "Bool", [instruction("bool", if node.text == "true" { 1 } else { 0 })]) }
    let loc = local_index(node.text, locals)
    return expr_ok(at + 1, locals[loc].kind, [instruction("load", loc)]) when loc >= 0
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
  if node.kind == "unary" {
    return expr_fail("unary-type", at) unless (node.text == "-" and left.kind == "Int") or (node.text == "!" and left.kind == "Bool")
    return expr_ok(left.next, left.kind, left.code + [instruction(if node.text == "-" { "neg" } else { "not" })])
  }
  return expr_fail("unknown-node", at) unless node.kind == "binary"
  let right = expression(nodes, left.next, locals, functions)
  return right unless right.ok
  let op = node.text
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
    return expr_fail("equality-type", at) unless left.kind == right.kind
    return expr_ok(right.next, "Bool", left.code + right.code + [instruction(op)])
  }
  expr_fail("operator", at)
}

type Lowered = {ok: Bool, reason: Str, function: Compiled?}

pure lower_fail(reason: Str) -> Lowered { Lowered(false, reason, null) }

pure lower(decl: function_parser.Function, functions: List[Compiled]) -> Lowered {
  return lower_fail("declaration-kind") unless decl.kind == "pure"
  return lower_fail("return-type") unless decl.return_type in ["Int", "Bool"]
  return lower_fail("duplicate-function") when function_index(decl.name, functions) >= 0
  var locals: List[Local] = []
  for p in decl.params {
    return lower_fail("parameter-type") unless p.type_name in ["Int", "Bool"]
    return lower_fail("duplicate-parameter") when local_index(p.name, locals) >= 0
    locals += [Local(name: p.name, kind: p.type_name, mutable: false)]
  }
  var code: List[Instruction] = []
  for i in range(decl.statements.len()) {
    let stmt = decl.statements[i]
    let last = i == decl.statements.len() - 1
    return lower_fail("nonterminal-return-or-expression") when !last and stmt.kind in ["return", "expr"]
    return lower_fail("missing-terminal") when last and stmt.kind not in ["return", "expr"]
    let value = expression(stmt.tree, 0, locals, functions)
    return lower_fail(value.reason) unless value.ok
    return lower_fail("partial-expression") unless value.next == stmt.tree.len()
    if stmt.kind in ["let", "var"] {
      return lower_fail("duplicate-local") when local_index(stmt.target, locals) >= 0
      let slot = locals.len()
      locals += [Local(name: stmt.target, kind: value.kind, mutable: stmt.kind == "var")]
      code += value.code; code += [instruction("store", slot)]
    } else if stmt.kind == "assign" {
      let slot = local_index(stmt.target, locals)
      return lower_fail("unknown-assignment") when slot < 0
      return lower_fail("immutable-assignment") unless locals[slot].mutable
      return lower_fail("assignment-type") unless locals[slot].kind == value.kind
      if stmt.op == "=" { code += value.code; code += [instruction("store", slot)] } else {
        return lower_fail("compound-type") unless value.kind == "Int" and stmt.op in ["+=", "-=", "*=", "/=", "%="]
        code += [instruction("load", slot)] + value.code + [instruction(stmt.op.byte_slice(0, 1)), instruction("store", slot)]
      }
    } else {
      return lower_fail("return-type") unless value.kind == decl.return_type
      code += value.code; code += [instruction("return")]
    }
  }
  return lower_fail("empty-body") when code.is_empty()
  Lowered(true, "", Compiled(name: decl.name, params: [p.type_name for p in decl.params], return_type: decl.return_type, slots: locals.len(), code:))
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
    let parsed = function_parser.parse_function(source.byte_slice(start, tokens[end].end - start))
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
  Program(true, "", functions)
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

pure execute_function(functions: List[Compiled], index: Int, args: List[Value]) -> Execution {
  let fn = functions[index]
  var slots = args + [int_value(0) for _ in range(fn.slots - args.len())]
  var stack: List[Value] = []
  var ip = 0
  while ip < fn.code.len() {
    let inst = fn.code[ip]
    let op = inst.op
    let n = stack.len()
    if op == "int" { stack += [int_value(inst.arg)] } else if op == "bool" { stack += [bool_value(inst.arg == 1)] } else if op == "load" { stack += [slots[inst.arg]] } else if op == "store" { slots[inst.arg] = stack[n - 1]; stack = stack[..n - 1] } else if op == "return" { return success(stack[n - 1]) } else if op == "call" {
      let start = n - functions[inst.arg].params.len()
      let result = execute_function(functions, inst.arg, stack[start..])
      return result unless result.ok
      stack = stack[..start] + [result.value]
    } else if op in ["and-skip", "or-skip"] {
      let b = stack[n - 1].boolean
      if (op == "and-skip" and !b) or (op == "or-skip" and b) { ip += inst.arg; continue }
      stack = stack[..n - 1]
    } else if op == "neg" {
      let x = stack[n - 1].integer
      return failure("integer-overflow") when x == min_int
      stack[n - 1] = int_value(-x)
    } else if op == "not" {
      stack[n - 1] = bool_value(!stack[n - 1].boolean)
    } else {
      let result = binary(op, stack[n - 2], stack[n - 1])
      return result unless result.ok
      stack = stack[..n - 2] + [result.value]
    }
    ip += 1
  }
  failure("internal-no-return")
}

## Execute only admitted typed bytecode generated by the compiler.
export pure execute(program: Program) -> Execution {
  return failure("not-compiled") unless program.admitted
  execute_function(program.functions, program.functions.len() - 1, [])
}
