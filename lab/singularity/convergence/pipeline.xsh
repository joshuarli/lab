##! Narrow source-to-typed-bytecode pipeline. It never evaluates source text.
use control_parser
use lexer
use parser
use schemas

## Type-checked instruction carrying only a numeric argument or typed opcode.
export type Instruction = {op: Str, arg: Int, data: List[Int], kind: Str}
## Function bytecode with fixed parameter signature, slots and return type.
export type Compiled = {name: Str, params: List[Str], return_type: Str, slots: Int, slot_types: List[Str], code: List[Instruction]}
## Whole compile result; a refusal carries no executable instructions.
export type Program = {admitted: Bool, reason: Str, functions: List[Compiled], schemas: List[schemas.Schema], observer: Str}
## Typed runtime value for the closed subset, including nominal checked Result[Int].
export type Value = {kind: Str, integer: Int, boolean: Bool, data: List[Int], present: Bool, fields: List[FieldValue], variant: Str, payload_kind: Str, observer: Str}
## Flat typed field storage; schema names/order authenticate record/tag layout.
export type FieldValue = {name: Str, kind: Str, integer: Int, boolean: Bool, data: List[Int]}
## Execution result with explicit semantic error class, no partial output.
export type Execution = {ok: Bool, error: Str, value: Value}

type Local = {name: Str, kind: Str, mutable: Bool, slot: Int}
type Expr = {ok: Bool, reason: Str, next: Int, kind: Str, code: List[Instruction]}
const max_int = 9223372036854775807
const min_int = 0 - max_int - 1
const max_steps = 4096

pure instruction(op: Str, arg = 0, data: List[Int] = [], kind = "") -> Instruction { Instruction(op:, arg:, data:, kind:) }
pure expr_fail(reason: Str, at: Int) -> Expr { Expr(ok: false, reason:, next: at, kind: "", code: []) }
pure expr_ok(next: Int, kind: Str, code: List[Instruction]) -> Expr { Expr(ok: true, reason: "", next:, kind:, code:) }
pure refused(reason: Str) -> Program { Program(admitted:false, reason:, functions:[], schemas:[], observer:"") }
pure flat(kind: Str, integer = 0, boolean = false, data: List[Int] = [], present = false) -> Value { Value(kind:, integer:, boolean:, data:, present:, fields:[], variant:"", payload_kind:"", observer:"") }
pure int_value(i: Int) -> Value { flat("Int", integer:i) }
pure bool_value(b: Bool) -> Value { flat("Bool", boolean:b) }
pure bytes_value(data: List[Int]) -> Value { flat("Bytes", data:) }
pure list_value(data: List[Int]) -> Value { flat("List[Int]", data:) }
pure optional_int(value: Int, present: Bool) -> Value { flat("OptionalInt", integer:value, present:) }
pure field_value(value: Value, name: Str) -> FieldValue { FieldValue(name:,kind:value.kind,integer:value.integer,boolean:value.boolean,data:value.data) }
pure read_field(value: FieldValue) -> Value { flat(value.kind,integer:value.integer,boolean:value.boolean,data:value.data) }
pure aggregate_value(kind: Str, fields: List[FieldValue], variant = "") -> Value { {...flat(kind), fields: fields, variant: variant} }
pure wrap_result(value: Value, kind: Str, ok: Bool) -> Value { {...value, kind: kind, present: ok, payload_kind: value.kind} }
pure unwrap_result(value: Value) -> Value { {...value, kind: value.payload_kind, present: false, payload_kind: ""} }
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

# Skip exactly one preorder tree, preserving physical source order.
pure tree_end(nodes: List[parser.Node], at: Int) -> Int {
  var need=1
  var p=at
  while p<nodes.len() and need>0 {
    need += nodes[p].arity - 1
    p += 1
  }
  if need==0 { p } else { -1 }
}
type ResolvedVariant = {schema_index: Int, variant_index: Int}
pure enum_lookup(all: List[schemas.Schema], name: Str) -> ResolvedVariant? {
  for i in range(all.len()) {
    if all[i].kind=="enum" {
      let variant=schemas.variant_at(all[i],name)
      return ResolvedVariant(schema_index:i,variant_index:variant) when variant>=0
    }
  }
  null
}
pure variant_expression(nodes: List[parser.Node], next_at: Int, arity: Int, owner: Int, variant: Int, locals: List[Local], functions: List[Compiled], all: List[schemas.Schema]) -> Expr {
  let fs=all[owner].variants[variant].fields
  return expr_fail("variant-arity",next_at) unless arity==fs.len()
  var next=next_at
  var code: List[Instruction] = []
  for f in fs {
    let value=expression(nodes,next,locals,functions,all,f.kind)
    return value unless value.ok
    return expr_fail("variant-field-type",next_at) unless value.kind==f.kind
    next=value.next
    code+=value.code
  }
  expr_ok(next,all[owner].name,code+[instruction("variant-build",owner,data:[variant])])
}
pure expression(nodes: List[parser.Node], at: Int, locals: List[Local], functions: List[Compiled], all: List[schemas.Schema], expected = "") -> Expr {
  return expr_fail("tree", at) when at >= nodes.len()
  let node = nodes[at]
  if node.kind == "list" {
    return expr_fail("list-limit", at) when node.arity > 1024
    var next = at + 1
    var code: List[Instruction] = []
    for _ in range(node.arity) {
      let item = expression(nodes, next, locals, functions, all)
      return item unless item.ok
      return expr_fail("list-element-type", at) unless item.kind == "Int"
      next = item.next
      code += item.code
    }
    return expr_ok(next, "List[Int]", code + [instruction("list-build", node.arity)])
  }
  if node.kind=="record" {
    var next=at+1
    var names = []
    var starts = []
    for _ in range(node.arity) {
      return expr_fail("record-tree",at) when next>=nodes.len() or nodes[next].kind!="record-field" or nodes[next].text in names
      names += [nodes[next].text]
      starts += [next+1]
      next=tree_end(nodes,next+1)
      return expr_fail("record-tree",at) when next<0
    }
    let eligible: List[Int] = collect {
      for i in range(all.len()) {
        let schema = all[i]
        if schema.kind == "record" and schema.fields.len() == names.len() and [f for f in schema.fields if f.name not in names].is_empty() {
          yield i
        }
      }
    }
    let wanted=schemas.find(all,expected)
    var index=-1
    if wanted>=0 and all[wanted].kind=="record" {
      return expr_fail("record-context",at) unless wanted in eligible
      index=wanted
    } else {
      return expr_fail("record-ambiguous-or-unknown",at) unless eligible.len()==1
      index=eligible[0]
    }
    let schema=all[index]
    var code: List[Instruction] = []
    let order: List[Int] = collect {
      for i in range(names.len()) {
        let f = schemas.field_at(schema.fields, names[i])
        let child = expression(nodes, starts[i], locals, functions, all, schema.fields[f].kind)
        return child unless child.ok
        return expr_fail("record-field-type", at) unless child.kind == schema.fields[f].kind and child.next == tree_end(
          nodes,
          starts[i],
        )
        yield f
        code += child.code
      }
    }
    return expr_ok(next,schema.name,code+[instruction("record-build",index,data:order)])
  }
  if node.kind=="qualified" {
    let parts=node.text.split(".")
    let owner=schemas.find(all,parts[0])
    return expr_fail("qualified-error-family",at) when owner<0 or all[owner].kind!="error"
    let v=schemas.variant_at(all[owner],parts[1])
    return expr_fail("unknown-error-variant",at) when v<0
    return variant_expression(nodes,at+1,node.arity,owner,v,locals,functions,all)
  }
  if node.kind=="text" {
    return expr_fail("text-scope",at) when all.is_empty()
    let scanned=lexer.lex_flat(node.text)
    return expr_fail("text-literal",at) unless scanned.admitted and scanned.diagnostics.is_empty() and scanned.decoded.len()==1
    let raw=bytes.from_text(scanned.decoded[0].text)
    return expr_fail("text-limit",at) when raw.len()>1024
    return expr_ok(at+1,"Str",[instruction("text",data:[raw.byte_at(i) ?? 0 for i in range(raw.len())])])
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
    if let resolved=enum_lookup(all,node.text) {
      return variant_expression(nodes,at+1,0,resolved.schema_index,resolved.variant_index,locals,functions,all)
    }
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
    if name in ["Ok","Err"] {
      return expr_fail("result-arity",at) unless node.arity==2
      guard let target=schemas.result_parts(expected) else { return expr_fail("result-context",at) }
      let value=expression(nodes,at+2,locals,functions,all,if name=="Ok" { target.value } else { target.error })
      return value unless value.ok
      let compatible=if name=="Ok" { value.kind==target.value } else { schemas.compatible_error(all,value.kind,target.error) }
      return expr_fail("result-payload-type",at) unless compatible
      return expr_ok(value.next,expected,value.code+[instruction(if name=="Ok" { "result-ok" } else { "result-err" },kind:expected)])
    }
    if let resolved=enum_lookup(all,name) {
      return variant_expression(nodes,at+2,node.arity - 1,resolved.schema_index,resolved.variant_index,locals,functions,all)
    }
    let index = function_index(name, functions)
    return expr_fail("unknown-or-forward-call", at) when index < 0
    let fn = functions[index]
    return expr_fail("arity", at) when node.arity != fn.params.len() + 1
    var next = at + 2
    var code: List[Instruction] = []
    for kind in fn.params {
      let value = expression(nodes, next, locals, functions, all, kind)
      return value unless value.ok
      return expr_fail("argument-type", at) unless value.kind == kind
      next = value.next
      code += value.code
    }
    return expr_ok(next, fn.return_type, code + [instruction("call", index)])
  }
  let left = expression(nodes, at + 1, locals, functions, all, if node.kind=="group" { expected } else { "" })
  return left unless left.ok
  return left when node.kind == "group"
  if node.kind == "result-try" {
    guard let parts=schemas.result_parts(left.kind) else { return expr_fail("result-try-type",at) }
    return expr_ok(left.next, parts.value, left.code + [instruction("result-try")])
  }
  if node.kind == "result-status" {
    return expr_fail("result-status-type", at) when schemas.result_parts(left.kind)==null
    return expr_ok(left.next, "Bool", left.code + [instruction(if node.text == "Ok" { "result-is-ok" } else { "result-is-err" })])
  }
  if node.kind == "index" {
    return expr_fail("list-receiver", at) unless left.kind == "List[Int]"
    let index = expression(nodes, left.next, locals, functions, all)
    return index unless index.ok
    return expr_fail("list-index-type", at) unless index.kind == "Int"
    if node.text == "from-end" and nodes[at + 1].kind == "list" {
      let magnitude = nodes[left.next + 1].text.parse_int() ?? 0
      return expr_fail("literal-index-out-of-range", at) when magnitude > nodes[at + 1].arity
    }
    return expr_ok(index.next, "Int", left.code + index.code + [instruction(if node.text == "from-end" { "list-index-end" } else { "list-index" })])
  }
  if node.kind=="field" {
    let owner=schemas.find(all,left.kind)
    return expr_fail("record-receiver",at) when owner<0 or all[owner].kind!="record"
    let slot=schemas.field_at(all[owner].fields,node.text)
    return expr_fail("unknown-field",at) when slot<0
    return expr_ok(left.next,all[owner].fields[slot].kind,left.code+[instruction("record-field",owner,data:[slot])])
  }
  if node.kind == "method" {
    return expr_fail("method-receiver", at) unless left.kind in ["Bytes", "List[Int]"]
    if node.text == "len" {
      return expr_fail("method-arity", at) unless node.arity == 1
      return expr_ok(left.next, "Int", left.code + [instruction(if left.kind == "Bytes" { "byte-len" } else { "list-len" })])
    }
    return expr_fail("method-arity", at) unless node.text == "byte_at" and node.arity == 2 and left.kind == "Bytes"
    let index = expression(nodes, left.next, locals, functions, all)
    return index unless index.ok
    return expr_fail("byte-index-type", at) unless index.kind == "Int"
    return expr_ok(index.next, "OptionalInt", left.code + index.code + [instruction("byte-at")])
  }
  if node.kind == "unary" {
    return expr_fail("unary-type", at) unless (node.text == "-" and left.kind == "Int") or (node.text == "!" and left.kind == "Bool")
    return expr_ok(left.next, left.kind, left.code + [instruction(if node.text == "-" { "neg" } else { "not" })])
  }
  return expr_fail("unknown-node", at) unless node.kind == "binary"
  let right = expression(nodes, left.next, locals, functions, all, if node.text in ["==","!="] { left.kind } else { "" })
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
    return expr_fail("equality-type", at) unless left.kind == right.kind and schemas.valid_type(all,left.kind) and (left.kind in ["Int","Bool"] or !all.is_empty())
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

pure lower_block(nodes: List[control_parser.Node], inherited: List[Local], initial_types: List[Str], functions: List[Compiled], all: List[schemas.Schema], return_type: Str, top: Bool) -> LowerBlock {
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
    var expected=""
    if stmt.kind=="return" or (top and last and stmt.kind=="expr") { expected=return_type }
    if stmt.kind=="assign" {
      let found=local_index(stmt.target,locals)
      if found>=0 { expected=locals[found].kind }
    }
    let value = expression(stmt.tree, 0, locals, functions, all,expected)
    return block_fail(value.reason) unless value.ok
    return block_fail("partial-expression") unless value.next == stmt.tree.len()
    if stmt.kind == "break-when" {
      return block_fail("break-type") unless value.kind == "Bool"
      code += value.code
      code += [instruction("jump-false-pop", 2), instruction("break-placeholder")]
    } else if stmt.kind == "for" {
      return block_fail("range-type") unless value.kind == "Int"
      let bound = slot_types.len()
      let index = bound + 1
      slot_types += ["Int", "Int"]
      let binding = Local(name: stmt.target, kind: "Int", mutable: false, slot: index)
      let body = lower_block(nodes[at + 1..next], locals + [binding], slot_types, functions, all, return_type, false)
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
      let yes = lower_block(nodes[at + 1..at + 1 + row.first_count], locals, slot_types, functions, all, return_type, false)
      return yes unless yes.ok
      slot_types = yes.slot_types
      if stmt.kind == "if" {
        let no = lower_block(nodes[at + 1 + row.first_count..next], locals, slot_types, functions, all, return_type, false)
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
      let index = expression(row.index_tree, 0, locals, functions, all)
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

pure lower(decl: control_parser.Function, functions: List[Compiled], all: List[schemas.Schema]) -> Lowered {
  let head = decl.header
  return lower_fail("declaration-kind") unless head.kind == "pure"
  return lower_fail("return-type") unless schemas.valid_type(all,head.return_type) and (head.return_type in ["Int","Bool","List[Int]"] or !all.is_empty()) and head.return_type!="OptionalInt"
  return lower_fail("duplicate-function") when function_index(head.name, functions) >= 0
  var locals: List[Local] = []
  for p in head.params {
    return lower_fail("parameter-type") unless schemas.valid_type(all,p.type_name) and (p.type_name in ["Int","Bool","Bytes","List[Int]"] or !all.is_empty()) and p.type_name!="OptionalInt"
    return lower_fail("duplicate-parameter") when local_index(p.name, locals) >= 0
    locals += [Local(name: p.name, kind: p.type_name, mutable: false, slot: locals.len())]
  }
  let params = [p.type_name for p in head.params]
  let block = lower_block(decl.nodes, locals, params, functions, all, head.return_type, true)
  return lower_fail(block.reason) unless block.ok
  return lower_fail("missing-terminal") unless block.terminal
  Lowered(true, "", Compiled(name: head.name, params:, return_type: head.return_type, slots: block.slot_types.len(), slot_types: block.slot_types, code: block.code))
}

# Verify compiler-produced bytecode via a typed stack worklist. Every reachable
# target has one exact stack signature; branches and loop joins agree.
type Trace = {at: Int, stack: List[Str]}
type Seen = {visited: Bool, stack: List[Str]}

pure verify_function(fn: Compiled, earlier: List[Compiled], all: List[schemas.Schema]) -> Bool {
  let limit = fn.code.len()
  return false when limit == 0 or fn.slots != fn.slot_types.len() or fn.params.len() > fn.slots
  return false unless fn.slot_types[..fn.params.len()] == fn.params and schemas.valid_type(all,fn.return_type)
  for kind in fn.slot_types { return false unless schemas.valid_type(all,kind) }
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
    if op=="text" {
      return false when row.data.len()>1024
      guard let raw=bytes.from_ints(row.data) else { return false }
      return false when raw.utf8() is Err(_)
      stack += ["Str"]
    } else if op=="record-build" {
      return false when row.arg<0 or row.arg>=all.len() or all[row.arg].kind!="record"
      let fs=all[row.arg].fields
      let count=fs.len()
      return false when row.data.len()!=count or n<count
      var seen_fields=[]
      for i in range(count) {
        let field=row.data[i]
        return false when field<0 or field>=count or field in seen_fields or stack[n - count+i]!=fs[field].kind
        seen_fields += [field]
      }
      stack=[@stack[..n - count],all[row.arg].name]
    } else if op=="record-field" {
      return false when row.arg<0 or row.arg>=all.len() or all[row.arg].kind!="record" or row.data.len()!=1 or n<1 or stack[-1]!=all[row.arg].name
      let fs=all[row.arg].fields
      return false when row.data[0]<0 or row.data[0]>=fs.len()
      stack[n - 1]=fs[row.data[0]].kind
    } else if op=="variant-build" {
      return false when row.arg<0 or row.arg>=all.len() or all[row.arg].kind not in ["enum","error"] or row.data.len()!=1 or row.data[0]<0 or row.data[0]>=all[row.arg].variants.len()
      let fs=all[row.arg].variants[row.data[0]].fields
      return false when n<fs.len() or stack[n - fs.len()..]!=[f.kind for f in fs]
      stack=[@stack[..n - fs.len()],all[row.arg].name]
    } else if op in ["result-ok","result-err"] {
      guard let target=schemas.result_parts(row.kind) else { return false }
      return false unless schemas.valid_type(all,row.kind) and n>=1
      let compatible=if op=="result-ok" { stack[-1]==target.value } else { schemas.compatible_error(all,stack[-1],target.error) }
      return false unless compatible
      stack[n - 1]=row.kind
    } else if op in ["result-is-ok","result-is-err","result-try"] {
      return false when n<1
      guard let source=schemas.result_parts(stack[-1]) else { return false }
      if op=="result-try" {
        guard let target=schemas.result_parts(fn.return_type) else { return false }
        return false unless schemas.compatible_error(all,source.error,target.error)
      }
      stack[n - 1]=if op=="result-try" { source.value } else { "Bool" }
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
      return false when n < 2 or stack[n - 2] != stack[n - 1] or !schemas.valid_type(all,stack[n - 1])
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
  return false unless program.admitted and !program.functions.is_empty() and schemas.valid(program.schemas)
  for i in range(program.functions.len()) {
    return false unless verify_function(program.functions[i], program.functions[..i],program.schemas)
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
  var all: List[schemas.Schema] = []
  while at<n {
    if tokens[at].tag in [14,15] { at+=1;continue }
    break when tokens[at].lexeme not in ["type","enum","error"]
    let parsed=schemas.declaration(tokens,at)
    guard let schema=parsed.schema else { return refused(parsed.reason) }
    all += [schema]
    return refused("invalid-schema") unless schemas.valid(all)
    at=parsed.next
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
    let lowered = lower(decl, functions, all)
    guard let fn = lowered.function else { return refused(lowered.reason) }
    functions += [fn]
    return refused("function-limit") when functions.len() > 16
    at = end + 1
  }
  return refused("entry") when functions.is_empty() or at + 3 >= n
  let entry = functions[-1]
  let record=schemas.find(all,entry.return_type)
  let aggregate=entry.return_type=="List[Int]" or (record>=0 and all[record].kind=="record")
  return refused("record-output-bytes") when record>=0 and ![f for f in all[record].fields if f.kind=="Bytes"].is_empty()
  let checked=schemas.result_parts(entry.return_type)!=null
  var observer=""
  var family=""
  var variant=""
  if checked {
    guard let observed = schemas.result_parts(entry.return_type) else { return refused("result-observer-type") }
    let output = schemas.find(all, observed.value)
    let json_value = observed.value in ["Int", "Bool", "List[Int]", "Str"] or (output >= 0 and all[output].kind == "record" and [f for f in all[output].fields if f.kind == "Bytes"].is_empty())
    return refused("result-observer-type") unless json_value
    for source_error in all {
      if source_error.kind == "error" and (observed.error == "Error" or observed.error == source_error.name) {
        for member in source_error.variants {
          let message = schemas.field_at(member.fields, "message")
          return refused("result-observer-message") when message < 0 or member.fields[message].kind != "Str"
        }
      }
    }
    return refused("result-observer") when at+62>=n
    family=tokens[at+49].lexeme
    variant=tokens[at+51].lexeme
    let schema=schemas.find(all,family)
    return refused("result-observer-family") when schema<0 or all[schema].kind!="error"
    let v=schemas.variant_at(all[schema],variant)
    return refused("result-observer-variant") when v<0
    let field=schemas.field_at(all[schema].variants[v].fields,"message")
    return refused("result-observer-message") when field<0 or all[schema].variants[v].fields[field].kind!="Str"
    observer=family+"."+variant
  }
  return refused("entry-result-type") unless aggregate or checked or entry.return_type in ["Int","Bool"]
  let expected = if checked { ["match", "main", "(", ")", "{", "Ok", "(", "value", ")", "=>", "print", "(", "json", ".", "encode", "(", "{", "ok", ":", "true", ",", "value", ":", "value", "}", ")", "?", ")", ";", "Err", "(", "error", ")", "=>", "print", "(", "json", ".", "encode", "(", "{", "ok", ":", "false", ",", "nominal", ":", "error", "is", family, ".", variant, ",", "message", ":", "error", ".", "message", "}", ")", "?", ")", "}"] } else if aggregate { ["print", "(", "json", ".", "encode", "(", "main", "(", ")", ")", "?", ")"] } else { ["print", "main", "(", ")"] }
  return refused("entry") when at + expected.len() > n or [t.lexeme for t in tokens[at..at + expected.len()]] != expected
  return refused("entry-glue") when !aggregate and !checked and tokens[at + 1].end != tokens[at + 2].start
  at += expected.len()
  while at < n and tokens[at].tag in [14, 15] { at += 1 }
  return refused("trailing-source") unless at == n
  return refused("main-signature") unless entry.name == "main" and entry.params.is_empty()
  let program=Program(admitted:true,reason:"",functions:,schemas:all,observer:)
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
  program.admitted and program.reason == "" and !program.functions.is_empty() and program.functions[-1].name == "main" and program.functions[-1].params.is_empty()
}

# Authenticate actual accepted source observer domain against the same
# immutable ordered schema table, not merely a caller-provided tag.
pure observer_valid(program: Program) -> Bool {
  let all = program.schemas
  let returned = program.functions[-1].return_type
  if let observed = schemas.result_parts(returned) {
    let record = schemas.find(all, observed.value)
    let json_value = observed.value in ["Int", "Bool", "List[Int]", "Str"] or (record >= 0 and all[record].kind == "record" and [f for f in all[record].fields if f.kind == "Bytes"].is_empty())
    return false unless json_value
    for source_error in all {
      if source_error.kind == "error" and (observed.error == "Error" or observed.error == source_error.name) {
        for member in source_error.variants {
          let message = schemas.field_at(member.fields, "message")
          return false when message < 0 or member.fields[message].kind != "Str"
        }
      }
    }
    let parts = program.observer.split(".")
    return false unless parts.len() == 2
    let owner = schemas.find(all, parts[0])
    return false when owner < 0 or all[owner].kind != "error"
    let variant = schemas.variant_at(all[owner], parts[1])
    return false when variant < 0
    let fields = all[owner].variants[variant].fields
    let field = schemas.field_at(fields, "message")
    # An explicitly different family/variant is a valid negative
    # observation; do not conflate it with the actual payload identity.
    return field >= 0 and fields[field].kind == "Str"
  }
  return false unless program.observer == ""
  let record = schemas.find(all, returned)
  returned in ["Int", "Bool", "List[Int]"] or (record >= 0 and all[record].kind == "record" and [f for f in all[record].fields if f.kind == "Bytes"].is_empty())
}

# Source-expressible ABI and canonical instruction channels. The old
# typed verifier remains unchanged; it deliberately does not authenticate
# unused operands or the full source-level call boundary.
pure authenticate_shape(program: Program) -> Bool {
  return false unless entry_abi(program) and verify_program(program) and observer_valid(program)
  let all = program.schemas
  var names: List[Str] = []
  for fn in program.functions {
    return false when fn.name == "" or fn.name in names
    names += [fn.name]
    return false unless schemas.valid_type(all, fn.return_type) and (fn.return_type in ["Int", "Bool", "List[Int]"] or !all.is_empty()) and fn.return_type != "OptionalInt"
    for param in fn.params {
      return false unless schemas.valid_type(all, param) and (param in ["Int", "Bool", "Bytes", "List[Int]"] or !all.is_empty()) and param != "OptionalInt"
    }
    return false unless all_reachable(fn)
    for row in fn.code {
      if row.op not in ["int", "bool", "load", "store", "call", "list-build", "jump", "jump-false-pop", "and-skip", "or-skip", "fallback-skip", "record-build", "record-field", "variant-build"] {
        return false when row.arg != 0
      }
      if row.op not in ["bytes", "text", "record-build", "record-field", "variant-build"] { return false unless row.data.is_empty() }
      if row.op not in ["result-ok", "result-err"] { return false unless row.kind == "" }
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

# Projection plans are private, derived only after the typed certificate
# authenticates the immutable freshly compiled source Program.
type ProjectionField = {field: Int, field_name: Str, kind: Str, producer_start: Int, producer_end: Int, raw_literal: Int, neg: Bool, source_span: List[Int]}
type ProjectionArg = {slot: Int, schema_index: Int, schema_name: Str, build_pc: Int, permutation: List[Int], fields: List[ProjectionField]}
type ProjectionSite = {caller_index: Int, callee_index: Int, call_pc: Int, producer_start: Int, producer_end: Int, call_source_span: List[Int], arguments: List[ProjectionArg]}
type SourceFunction = {base: Int, declaration: control_parser.Function}
type SourceMatch = {span: List[Int], arguments: List[ProjectionArg]}

pure scalar_kind(kind: Str) -> Bool { kind in ["Int", "Bool"] }
pure scalar_record(all: List[schemas.Schema], kind: Str) -> Int {
  let i=schemas.find(all,kind)
  return -1 when i<0
  let schema=all[i]
  return -1 unless schema.kind=="record" and !schema.fields.is_empty() and [f for f in schema.fields if !scalar_kind(f.kind)].is_empty()
  i
}
pure predecessor_rows(fn: Compiled) -> List[List[Int]] {
  var rows: List[List[Int]] = [[] for _ in range(fn.code.len())]
  for pc in range(fn.code.len()) {
    for target in successors(fn,pc) {
      if pc not in rows[target] { rows[target] += [pc] }
    }
  }
  rows
}
pure repeated_pc(pred: List[List[Int]], pc: Int) -> Bool {
  var work=pred[pc]
  var seen: List[Bool]=[false for _ in range(pred.len())]
  var at=0
  while at<work.len() {
    let prior=work[at]
    at+=1
    return true when prior==pc
    if !seen[prior] { seen[prior]=true;work+=pred[prior] }
  }
  false
}
pure callee_projection(fn: Compiled, all: List[schemas.Schema]) -> Bool {
  return false when fn.params.is_empty() or [k for k in fn.params if scalar_record(all,k)<0].len()>0
  return false unless scalar_kind(fn.return_type) or scalar_record(all,fn.return_type)>=0
  return false when [k for k in fn.slot_types[fn.params.len()..] if !scalar_kind(k)].len()>0
  var used: List[Bool]=[false for _ in fn.params]
  for pc in range(fn.code.len()) {
    let row=fn.code[pc]
    return false unless row.op in ["int","bool","load","store","record-field","record-build","+","-","*","/","%","==","!=","<","<=",">",">=","neg","not","return"]
    return false when row.op=="return" and pc!=fn.code.len()-1
    return false when row.op=="store" and row.arg<fn.params.len()
    if row.op=="load" and row.arg<fn.params.len() {
      return false when pc+1>=fn.code.len()
      let next=fn.code[pc+1]
      return false unless next.op=="record-field" and next.arg==scalar_record(all,fn.params[row.arg])
      used[row.arg]=true
    }
    if row.op=="record-field" {
      return false when pc==0 or fn.code[pc - 1].op!="load" or fn.code[pc - 1].arg>=fn.params.len()
    }
    if row.op=="record-build" {
      return false unless row.arg==scalar_record(all,fn.return_type) and pc+1<fn.code.len() and fn.code[pc+1].op=="return"
    }
  }
  fn.code[-1].op=="return" and false not in used
}
# Reuse the original lexer/parser and same source declaration boundaries.
# No alternate text grammar, no externally supplied certificate.
pure projection_sources(source: Str, program: Program) -> List[SourceFunction]? {
  let scan=lexer.lex_flat(source)
  return null unless scan.admitted and scan.diagnostics.is_empty()
  let tokens=[t for t in scan.tokens if t.tag!=53]
  var at=0
  var all: List[schemas.Schema]=[]
  while at<tokens.len() {
    if tokens[at].tag in [14,15] { at+=1;continue }
    break when tokens[at].lexeme not in ["type","enum","error"]
    let row=schemas.declaration(tokens,at)
    guard let schema=row.schema else { return null }
    all += [schema]
    at=row.next
  }
  return null unless all==program.schemas
  var result: List[SourceFunction]=[]
  for fn in program.functions {
    while at<tokens.len() and tokens[at].tag in [14,15] { at+=1 }
    return null when at>=tokens.len() or tokens[at].lexeme!="pure"
    let base=tokens[at].start
    var depth=0
    var opened=false
    var end=-1
    for i in range(at,tokens.len()) {
      if tokens[i].lexeme=="{" { depth+=1;opened=true }
      if tokens[i].lexeme=="}" {
        depth -= 1
        if opened and depth==0 { end=i;break }
      }
    }
    return null when end<at
    let parsed=control_parser.parse(source.byte_slice(base,tokens[end].end - base))
    guard let decl=parsed.declaration else { return null }
    return null unless decl.header.name==fn.name and [p.type_name for p in decl.header.params]==fn.params and decl.header.return_type==fn.return_type
    result += [SourceFunction(base,decl)]
    at=end+1
  }
  result
}
pure match_source_call(nodes: List[parser.Node], at: Int, base: Int, name: Str, args: List[ProjectionArg], source: Str) -> SourceMatch? {
  let node=nodes[at]
  return null unless node.kind=="call" and node.arity==args.len()+1 and at+1<nodes.len() and nodes[at+1].kind=="atom" and nodes[at+1].text==name
  var next=at+2
  var bound: List[ProjectionArg]=[]
  for arg in args {
    return null when next>=nodes.len() or nodes[next].kind!="record" or nodes[next].arity!=arg.fields.len()
    let end=tree_end(nodes,next)
    next+=1
    var fields: List[ProjectionField]=[]
    for f in arg.fields {
      return null when next+1>=nodes.len() or nodes[next].kind!="record-field" or nodes[next].text!=f.field_name
      next+=1
      let start=base+nodes[next].start
      let finish=base+nodes[next].end
      if f.neg {
        return null unless nodes[next].kind=="unary" and nodes[next].text=="-" and next+1<nodes.len()
        next+=1
      }
      let expected=if f.kind=="Bool" { if f.raw_literal==1 { "true" } else { "false" } } else { f"{f.raw_literal}" }
      return null unless nodes[next].kind=="atom" and nodes[next].arity==0 and nodes[next].text==expected
      let literal=if f.neg { "-"+expected } else { expected }
      return null unless source.byte_slice(start,finish - start)==literal
      fields += [{...f, source_span:[start,finish]}]
      next+=1
    }
    return null unless next==end
    bound += [{...arg,fields:fields}]
  }
  return null unless next==tree_end(nodes,at)
  SourceMatch(span:[base+node.start,base+node.end],arguments:bound)
}
pure projection_site(program: Program, caller: Int, pc: Int, decl: SourceFunction, source: Str, pred: List[List[Int]]) -> ProjectionSite? {
  let fn=program.functions[caller]
  let call=fn.code[pc]
  return null unless call.op=="call" and call.arg<caller
  let callee=program.functions[call.arg]
  let all=program.schemas
  return null unless callee_projection(callee,all)
  var pos=pc - 1
  var args: List[ProjectionArg]=[]
  for offset in range(callee.params.len()) {
    let slot=callee.params.len()-1 - offset
    let owner=scalar_record(all,callee.params[slot])
    return null when pos<0 or fn.code[pos].op!="record-build" or fn.code[pos].arg!=owner
    let build=pos
    let order=fn.code[pos].data
    pos -= 1
    var fields: List[ProjectionField]=[]
    for off in range(order.len()) {
      let field=order[order.len()-1 - off]
      let meta=all[owner].fields[field]
      let last=pos
      let negative=pos>=0 and fn.code[pos].op=="neg"
      if negative { pos -= 1 }
      return null when pos<0
      let literal=fn.code[pos]
      let valid=if meta.kind=="Int" { literal.op=="int" and literal.arg>=0 } else { literal.op=="bool" and !negative and literal.arg in [0,1] }
      return null unless valid
      fields=[ProjectionField(field:,field_name:meta.name,kind:meta.kind,producer_start:pos,producer_end:last,raw_literal:literal.arg,neg:negative,source_span:[])]+fields
      pos -= 1
    }
    args=[ProjectionArg(slot:,schema_index:owner,schema_name:all[owner].name,build_pc:build,permutation:order,fields:)]+args
  }
  let start=pos+1
  return null unless pred[start].len()==(if start==0 { 0 } else { 1 })
  for p in range(start,pc+1) {
    return null when repeated_pc(pred,p) or (p>start and pred[p]!=[p - 1])
  }
  # A distinct source call with identical lowering must not borrow this
  # literal AST witness. Require unique exact producer+call bytecode.
  let width=pc - start + 1
  let body=fn.code[start..pc+1]
  for other in range(fn.code.len()) {
    if other!=pc and other+1>=width and fn.code[other].op=="call" {
      return null when fn.code[other+1 - width..other+1]==body
    }
  }
  var matches: List[SourceMatch]=[]
  for statement in decl.declaration.nodes {
    for nodes in [statement.value.tree,statement.index_tree] {
      for i in range(nodes.len()) {
        if let witness=match_source_call(nodes,i,decl.base,callee.name,args,source) { matches += [witness] }
      }
    }
  }
  return null unless matches.len()==1
  let witness=matches[0]
  ProjectionSite(caller_index:caller,callee_index:call.arg,call_pc:pc,producer_start:start,producer_end:pc,call_source_span:witness.span,arguments:witness.arguments)
}
pure derive_projection(program: Program, source: Str) -> List[ProjectionSite] {
  guard let declarations=projection_sources(source,program) else { return [] }
  var sites: List[ProjectionSite]=[]
  for caller in range(program.functions.len()) {
    let fn=program.functions[caller]
    let pred=predecessor_rows(fn)
    for pc in range(fn.code.len()) {
      if let site=projection_site(program,caller,pc,declarations[caller],source,pred) { sites += [site] }
    }
  }
  sites
}
## Report only source - bound observed sites, never reusable plan authority.
export pure projection_plan_report(source: Str) -> Result[Str, Error] {
  let program=compile(source)
  let admitted=prepare_mode(program,"cert")
  return json.encode([]) when admitted.route==null
  json.encode(derive_projection(program,source))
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
type Route = {banked: Bool, checked_loads: Bool, layouts: List[SlotLayout], projection: Str, sites: List[ProjectionSite]}
pure boxed_route() -> Route { Route(banked: false, checked_loads: false, layouts: [], projection:"",sites:[]) }


# Side entries are not Values. No observer, equality, return, or ordinary
# record consumer can see the inert stack/slot position of a private bundle.
type ProjectionAt = {position: Int, owner: Int, columns: List[Int]}
type StepResult = {result: Execution, remaining: Int, materializations: Int}
## Observations only, including logical opcode reach, never the private plan.
export type ProjectionObservation = {fuel: FuelResult, materializations: Int}
pure step_result(result: Execution, remaining: Int, materializations: Int) -> StepResult {
  StepResult(result:,remaining:,materializations:)
}
pure projection_build(route: Route, index: Int, pc: Int) -> Bool {
  return false when route.projection==""
  for site in route.sites {
    if site.caller_index==index and ![a for a in site.arguments if a.build_pc==pc].is_empty() { return true }
  }
  false
}
pure projection_call(route: Route, index: Int, pc: Int) -> ProjectionSite? {
  for site in route.sites { return site when site.caller_index==index and site.call_pc==pc }
  null
}
pure execute_function(functions: List[Compiled], all: List[schemas.Schema], index: Int, args: List[Value], fuel: Int, route: Route, projected_args: List[ProjectionAt] = []) -> StepResult {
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
  var side: List[ProjectionAt] = []
  var materializations=0
  var ip = 0
  var remaining = fuel
  while ip < fn.code.len() {
    return step_result(failure("step-limit"), 0,materializations) when remaining == 0
    remaining -= 1
    let inst = fn.code[ip]
    let op = inst.op
    let n = stack.len()
    # No inert placeholder may reach ordinary observation, even if an
    # internally generated plan were inconsistent. All admitted paths were
    # proved before execution; this is an internal consistency guard.
    if !side.is_empty() {
      return step_result(failure("internal-projection-use"),remaining,materializations) unless op in ["int","bool","neg","record-build","record-field","call"]
      return step_result(failure("internal-projection-neg"),remaining,materializations) when op=="neg" and side[-1].position==n - 1
    }
    if op=="text" {
      stack += [flat("Str",data:inst.data)]
    } else if op=="record-build" {
      let schema=all[inst.arg]
      let count=schema.fields.len()
      let start=n - count
      let selected=projection_build(route,index,ip)
      if selected { materializations+=1 }
      return step_result(failure("internal-projection-build"),remaining,materializations) when !side.is_empty() and side[-1].position>=start
      if selected and route.projection=="replace" {
        var columns: List[Int]=[0 for _ in range(count)]
        for i in range(count) {
          let field=inst.data[i]
          let value=stack[start+i]
          columns[field]=if schema.fields[field].kind=="Bool" { if value.boolean { 1 } else { 0 } } else { value.integer }
        }
        side += [ProjectionAt(position:start,owner:inst.arg,columns:columns)]
        stack=stack[..start]+[int_value(0)]
      } else {
        var fields: List[FieldValue]=[]
        for i in range(count) {
          var source=0
          for j in range(count) { if inst.data[j]==i { source=j;break } }
          fields += [field_value(stack[start+source],schema.fields[i].name)]
        }
        stack=stack[..start]+[aggregate_value(schema.name,fields)]
      }
    } else if op=="record-field" {
      if !side.is_empty() and side[-1].position==n - 1 {
        let bundle=side[-1]
        return step_result(failure("internal-projection-owner"),remaining,materializations) unless bundle.owner==inst.arg
        let field=inst.data[0]
        let raw=bundle.columns[field]
        stack[n - 1]=if all[inst.arg].fields[field].kind=="Bool" { bool_value(raw==1) } else { int_value(raw) }
        side=side[..side.len() - 1]
      } else {
        stack[n - 1]=read_field(stack[n - 1].fields[inst.data[0]])
      }
    } else if op=="variant-build" {
      let schema=all[inst.arg]
      let v=schema.variants[inst.data[0]]
      let start=n - v.fields.len()
      let fields=[field_value(stack[start+i],v.fields[i].name) for i in range(v.fields.len())]
      stack=stack[..start]+[aggregate_value(schema.name,fields,variant:v.name)]
    } else if op in ["result-ok","result-err"] {
      stack[n - 1]=wrap_result(stack[n - 1],inst.kind,op=="result-ok")
    } else if op=="result-try" {
      let result=stack[n - 1]
      return step_result(success({...result, kind: fn.return_type}),remaining,materializations) unless result.present
      stack[n - 1]=unwrap_result(result)
    } else if op in ["result-is-ok","result-is-err"] {
      stack[n - 1]=bool_value(stack[n - 1].present == (op=="result-is-ok"))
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
      return step_result(failure("index-out-of-range"), remaining,materializations) when position < 0 or position >= data.len()
      stack = stack[..n - 2] + [int_value(data[position])]
    } else if op == "list-set" {
      var data = stack[n - 3].data
      let position = stack[n - 2].integer
      return step_result(failure("index-out-of-range"), remaining,materializations) when position < 0 or position >= data.len()
      data[position] = stack[n - 1].integer
      stack = stack[..n - 3] + [list_value(data)]
    } else if op == "list-concat" {
      let data = stack[n - 2].data + stack[n - 1].data
      return step_result(failure("collection-limit"), remaining,materializations) when data.len() > 1024
      stack = stack[..n - 2] + [list_value(data)]
    } else if op == "range-step" {
      let direction = if stack[n - 1].integer < 0 { -1 } else { 1 }
      let stepped = arithmetic("+", stack[n - 2].integer, direction)
      return step_result(stepped, remaining,materializations) unless stepped.ok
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
      let provided=[binding for binding in projected_args if binding.position==inst.arg]
      if !provided.is_empty() {
        side += [{...provided[0],position:n}]
        stack += [int_value(0)]
      } else if route.banked {
        return step_result(failure("uninitialized-slot"), remaining,materializations) when route.checked_loads and !initialized[inst.arg]
        let address = route.layouts[index].address[inst.arg]
        let item = if address.kind == "Int" { int_value(int_slots[address.column]) } else if address.kind == "Bool" { bool_value(bool_slots[address.column]) } else { aggregates[address.column] }
        stack += [item]
      } else { stack += [slots[inst.arg]] }
    } else if op == "store" {
      return step_result(failure("internal-projection-store"),remaining,materializations) when ![p for p in projected_args if p.position==inst.arg].is_empty()
      if route.banked {
        let address = route.layouts[index].address[inst.arg]
        if address.kind == "Int" { int_slots[address.column] = stack[n - 1].integer } else if address.kind == "Bool" { bool_slots[address.column] = stack[n - 1].boolean } else { aggregates[address.column] = stack[n - 1] }
        if route.checked_loads { initialized[inst.arg] = true }
      } else { slots[inst.arg] = stack[n - 1] }
      stack = stack[..n - 1]
    } else if op == "return" { return step_result(success(stack[n - 1]), remaining,materializations) } else if op == "call" {
      let start = n - functions[inst.arg].params.len()
      var transferred: List[ProjectionAt]=[]
      if !side.is_empty() {
        guard let site=projection_call(route,index,ip) else { return step_result(failure("internal-projection-call"),remaining,materializations) }
        return step_result(failure("internal-projection-arity"),remaining,materializations) unless side.len()==site.arguments.len() and site.callee_index==inst.arg
        for i in range(side.len()) {
          let bundle=side[i]
          return step_result(failure("internal-projection-call-shape"),remaining,materializations) unless bundle.position==start+i and bundle.owner==site.arguments[i].schema_index
          transferred += [{...bundle,position:i}]
        }
      }
      let call = execute_function(functions, all, inst.arg, stack[start..], remaining, route, transferred)
      materializations += call.materializations
      return step_result(call.result,call.remaining,materializations) unless call.result.ok
      side=[]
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
      return step_result(failure("integer-overflow"), remaining,materializations) when x == min_int
      stack[n - 1] = int_value(-x)
    } else if op == "not" {
      stack[n - 1] = bool_value(!stack[n - 1].boolean)
    } else {
      let result = binary(op, stack[n - 2], stack[n - 1])
      return step_result(result, remaining,materializations) unless result.ok
      stack = stack[..n - 2] + [result.value]
    }
    ip += 1
  }
  step_result(failure("internal-no-return"), remaining,materializations)
}

# Preserve entry-only observer and exact logical remaining budget.
pure run_entry_observed(program: Program, route: Route, fuel: Int) -> ProjectionObservation {
  let outcome=execute_function(program.functions,program.schemas,program.functions.len() - 1,[],fuel,route)
  let result=if outcome.result.ok { success({...outcome.result.value, observer:program.observer}) } else { outcome.result }
  ProjectionObservation(fuel:FuelResult(result,outcome.remaining),materializations:outcome.materializations)
}
pure run_entry(program: Program, route: Route) -> FuelResult {
  run_entry_observed(program,route,max_steps).fuel
}

## Execute only program IR produced and checked by the compiler, under a total step budget.
export pure execute(program: Program) -> Execution {
  return failure("not-compiled") unless program.admitted
  run_entry(program, boxed_route()).result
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
    Route(banked: true, checked_loads: mode == "banked", layouts: [slot_layout(fn) for fn in program.functions],projection:"",sites:[])
  }
  PreparedMode(route, "")
}

pure run_prepared(program: Program, prepared: PreparedMode) -> FuelResult {
  guard let route = prepared.route else { return FuelResult(failure(prepared.error), max_steps) }
  # execute_function allocates fresh frame, stack and initialized state
  # and receives the same initial logical fuel on every invocation.
  run_entry(program, route)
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

# Only the private source-compiled, independently checked Program enters
# these arms. No public caller can supply a budget or a projection plan.
type ProjectionPreparation = {route: Route?, error: Str}
pure prepare_projection(program: Program, source: Str, strategy: Str) -> ProjectionPreparation {
  let checked=prepare_mode(program,"cert")
  guard let route=checked.route else { return ProjectionPreparation(null,checked.error) }
  return ProjectionPreparation(route,"") when strategy=="cert"
  return ProjectionPreparation(null,"unknown-projection") unless strategy in ["probe","replace"]
  ProjectionPreparation({...route,projection:strategy,sites:derive_projection(program,source)},"")
}
## Batch observations from one immutable source-bound proof, fresh frames.
export type ProjectionBatch = {admitted: Bool, reason: Str, results: List[ProjectionObservation]}
## Execute a source-only bounded repeat under the selected certified or projection arm.
export pure execute_projection_batch(source: Str, strategy: Str, repetitions: Int) -> ProjectionBatch {
  return ProjectionBatch(false,"repeat-limit",[]) when repetitions<1 or repetitions>8
  let program=compile(source)
  let prepared=prepare_projection(program,source,strategy)
  guard let route=prepared.route else {
    return ProjectionBatch(program.admitted,program.reason,[ProjectionObservation(fuel:FuelResult(failure(prepared.error),max_steps),materializations:0) for _ in range(repetitions)])
  }
  ProjectionBatch(program.admitted,program.reason,[run_entry_observed(program,route,max_steps) for _ in range(repetitions)])
}
## Fixed internal exhaustive budget audit. No caller-controlled VM budget.
export type ProjectionBudget = {admitted: Bool, reason: Str, complete: Bool, baseline: List[ProjectionObservation], probe: List[ProjectionObservation], replacement: List[ProjectionObservation]}
## Audit each logical budget through one past the completion threshold.
export pure projection_budget_observations(source: Str) -> ProjectionBudget {
  let program=compile(source)
  let prep=prepare_projection(program,source,"cert")
  guard let cert=prep.route else { return ProjectionBudget(admitted:false,reason:program.reason,complete:true,baseline:[],probe:[],replacement:[]) }
  let full=run_entry_observed(program,cert,max_steps)
  let used=max_steps - full.fuel.remaining
  return ProjectionBudget(admitted:true,reason:"budget-audit-bound",complete:false,baseline:[],probe:[],replacement:[]) when used>128
  guard let probe=prepare_projection(program,source,"probe").route else { return ProjectionBudget(admitted:true,reason:"probe-prepare",complete:false,baseline:[],probe:[],replacement:[]) }
  guard let replacement=prepare_projection(program,source,"replace").route else { return ProjectionBudget(admitted:true,reason:"replacement-prepare",complete:false,baseline:[],probe:[],replacement:[]) }
  ProjectionBudget(admitted:true,reason:"",complete:true,baseline:[run_entry_observed(program,cert,b) for b in range(used+2)],probe:[run_entry_observed(program,probe,b) for b in range(used+2)],replacement:[run_entry_observed(program,replacement,b) for b in range(used+2)])
}

pure render_leaf(value: Value) -> Result[Str, Error] {
  return json.encode(value.data) when value.kind == "List[Int]"
  return json.encode(bytes.from_ints(value.data)?.utf8()?) when value.kind == "Str"
  return json.encode(value.boolean) when value.kind == "Bool"
  return json.encode(value.integer) when value.kind == "Int"
  Err(error.failure("non-JSON leaf"))
}
pure render_record(fields: List[FieldValue]) -> Result[Str, Error] {
  var pending=fields
  let parts: List[Str] = collect {
    while !pending.is_empty() {
      var best=0
      for i in range(pending.len()) { if pending[i].name < pending[best].name { best=i } }
      let row=pending[best]
      yield json.encode(row.name)? + ":" + render_leaf(read_field(row))?
      pending=pending[..best]+pending[best+1..]
    }
  }
  Ok("{" + parts.join(",") + "}")
}
pure render_value(value: Value) -> Result[Str, Error] {
  guard value.fields.is_empty() else { return render_record(value.fields) }
  render_leaf(value)
}
## Render only admitted typed values using the fixed independently witnessed observation adapter.
export pure render(value: Value) -> Result[Str, Error] {
  guard schemas.result_parts(value.kind)==null else {
    if value.present { return Ok("{\"ok\":true,\"value\":" + render_value(unwrap_result(value))? + "}") }
    var message=""
    for f in value.fields { if f.name=="message" and f.kind=="Str" { message=bytes.from_ints(f.data)?.utf8()? } }
    let nominal=value.payload_kind+"."+value.variant==value.observer
    return json.encode({ok: false, nominal: nominal, message: message})
  }
  render_value(value)
}
