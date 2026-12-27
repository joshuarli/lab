##! Compiler-local finite declaration schemas, all identities source-local and ordered.
use lexer

## Finite schema parser/checker helper.
export type Field = {name: Str, kind: Str}
## Finite schema parser/checker helper.
export type Variant = {name: Str, fields: List[Field]}
## Finite schema parser/checker helper.
export type Schema = {name: Str, kind: Str, fields: List[Field], variants: List[Variant]}
## Finite schema parser/checker helper.
export type TypePart = {name: Str, next: Int}
## Finite schema parser/checker helper.
export type Parsed = {ok: Bool, reason: Str, next: Int, schema: Schema?}
type Fields = {ok: Bool, next: Int, fields: List[Field]}

## Finite schema parser/checker helper.
export pure type_name(text: Str) -> Bool {
  let b = text.byte_at(0) ?? -1
  return false when b < 65 or b > 90
  for i in range(1, text.byte_len()) {
    let c = text.byte_at(i) ?? -1
    return false unless (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or (c >= 48 and c <= 57) or c == 95
  }
  true
}
## Finite schema parser/checker helper.
export pure field_name(text: Str) -> Bool {
  let b = text.byte_at(0) ?? -1
  return false unless (b >= 97 and b <= 122) or b == 95
  for i in range(1, text.byte_len()) {
    let c = text.byte_at(i) ?? -1
    return false unless (c >= 97 and c <= 122) or (c >= 48 and c <= 57) or (c >= 65 and c <= 90) or c == 95
  }
  true
}

## Finite schema parser/checker helper.
export pure leaf(kind: Str) -> Bool { kind in ["Int", "Bool", "Bytes", "List[Int]", "Str"] }
## Finite schema parser/checker helper.
export pure result_type(value: Str, error = "Error") -> Str { "Result[" + value + (if error == "Error" { "" } else { "," + error }) + "]" }
## Finite schema parser/checker helper.
export type ResultType = {value: Str, error: Str}
## Finite schema parser/checker helper.
export pure result_parts(kind: Str) -> ResultType? {
  return null unless kind.starts_with("Result[") and kind.ends_with("]")
  let inside = kind.byte_slice(7, kind.byte_len() - 8).split(",")
  return null when inside.len() < 1 or inside.len() > 2 or inside[0].is_empty()
  {value: inside[0], error: if inside.len() == 2 { inside[1] } else { "Error" }}
}
## Finite schema parser/checker helper.
export pure type_at(tokens: List[lexer.Token], at: Int) -> TypePart? {
  return null when at >= tokens.len() or tokens[at].tag != 0 or !type_name(tokens[at].lexeme)
  let name = tokens[at].lexeme
  if name == "List" {
    return null when at + 3 >= tokens.len() or tokens[at + 1].lexeme != "[" or tokens[at + 3].lexeme != "]"
    let element = tokens[at + 2].lexeme
    if element == "Int" {
      if at + 4 < tokens.len() and tokens[at + 4].lexeme == "?" { return TypePart("List[Int]?", at + 5) }
      return TypePart("List[Int]", at + 4)
    }
    return null when tokens[at + 2].tag != 0 or !type_name(element) or element in ["Bool", "Bytes", "Str", "List", "Result", "Error", "OptionalInt", "ParsedInt", "Ok", "Err"]
    return TypePart(record_list_type(element), at + 4)
  }
  if name == "Result" {
    return null when at + 3 >= tokens.len() or tokens[at + 1].lexeme != "[" or tokens[at + 2].lexeme == "Result"
    guard let value = type_at(tokens, at + 2) else { return null }
    return null when value.next >= tokens.len()
    if tokens[value.next].lexeme == "]" { return TypePart(result_type(value.name), value.next + 1) }
    return null when value.next + 2 >= tokens.len() or tokens[value.next].lexeme != "," or !type_name(tokens[value.next + 1].lexeme) or tokens[value.next + 2].lexeme != "]"
    return TypePart(result_type(value.name, tokens[value.next + 1].lexeme), value.next + 3)
  }
  TypePart(name, at + 1)
}

## Finite schema parser/checker helper.
export pure find(all: List[Schema], name: Str) -> Int {
  for i in range(all.len()) { return i when all[i].name == name }
  -1
}
## Finite schema parser/checker helper.
export pure field_at(fields: List[Field], name: Str) -> Int {
  for i in range(fields.len()) { return i when fields[i].name == name }
  -1
}
## Finite schema parser/checker helper.
export pure variant_at(schema: Schema, name: Str) -> Int {
  for i in range(schema.variants.len()) { return i when schema.variants[i].name == name }
  -1
}
## Construct the finite internal list type; element identity remains nominal.
export pure record_list_type(element: Str) -> Str { "List[" + element + "]" }
## Resolve only a homogeneous list of one known record, never a leaf kind.
export pure record_list_owner(all: List[Schema], kind: Str) -> Int {
  return -1 unless kind.starts_with("List[") and kind.ends_with("]")
  let element = kind.byte_slice(5, kind.byte_len() - 6)
  let i = find(all, element)
  if i >= 0 and all[i].kind == "record" and kind == record_list_type(element) { i } else { -1 }
}

## Finite schema parser/checker helper.
export pure value_type(all: List[Schema], kind: Str) -> Bool {
  return true when leaf(kind) or kind in ["OptionalInt", "ParsedInt", "List[Int]?"] or record_list_owner(all, kind) >= 0
  let i = find(all, kind)
  i >= 0 and all[i].kind in ["record", "enum", "error"]
}
## Finite schema parser/checker helper.
export pure valid_type(all: List[Schema], kind: Str) -> Bool {
  return true when value_type(all, kind)
  guard let parts = result_parts(kind) else { return false }
  let value = find(all, parts.value)
  let error = find(all, parts.error)
  (leaf(parts.value) or (value >= 0 and all[value].kind in ["record", "enum"])) and (parts.error == "Error" or (error >= 0 and all[error].kind == "error")) and result_type(parts.value, parts.error) == kind
}
## Finite schema parser/checker helper.
export pure compatible_error(all: List[Schema], actual: Str, wanted: Str) -> Bool {
  let i = find(all, actual)
  (actual == wanted and (actual == "Error" or (i >= 0 and all[i].kind == "error"))) or (wanted == "Error" and i >= 0 and all[i].kind == "error")
}

# Nested record fields refer only to earlier validated declarations. Variants
# keep their existing leaf-only ABI. This is a bounded research domain.
pure record_field_kind(all: List[Schema], kind: Str) -> Bool {
  if leaf(kind) { return true }
  let i = find(all, kind)
  i >= 0 and all[i].kind == "record"
}

## Whether a valid record uses the nested representation.
export pure nested_record(schema: Schema) -> Bool {
  schema.kind == "record" and ![f for f in schema.fields if !leaf(f.kind)].is_empty()
}

## A valid ordered record DAG's aggregate observer cannot hide Bytes.
export pure record_has_bytes(all: List[Schema], index: Int) -> Bool {
  for f in all[index].fields {
    return true when f.kind == "Bytes"
    if !leaf(f.kind) {
      let child = find(all, f.kind)
      return true when child < 0 or child >= index or record_has_bytes(all, child)
    }
  }
  false
}

pure fields_at(tokens: List[lexer.Token], at: Int, closing: Str, positional: Bool, prior: List[Schema] = []) -> Fields {
  var p = at
  var fields: List[Field] = []
  while p < tokens.len() and tokens[p].lexeme != closing {
    if tokens[p].tag in [14,15] { p += 1; continue }
    var name = f"_{fields.len()}"
    if !positional {
      return Fields(false,p,[]) when p + 2 >= tokens.len() or !field_name(tokens[p].lexeme) or tokens[p].tag != 0 or tokens[p + 1].lexeme != ":"
      name = tokens[p].lexeme
      p += 2
    }
    guard let part = type_at(tokens,p) else { return Fields(false,p,[]) }
    return Fields(false,p,[]) unless record_field_kind(prior, part.name) and field_at(fields,name) < 0 and fields.len() < 16
    fields += [Field(name:,kind:part.name)]
    p = part.next
    while p < tokens.len() and tokens[p].tag in [14,15] { p += 1 }
    if p < tokens.len() and tokens[p].lexeme == "," { p += 1; continue }
    break
  }
  return Fields(false,p,[]) when p >= tokens.len() or tokens[p].lexeme != closing
  Fields(true,p+1,fields)
}

pure bad(at: Int, reason: Str) -> Parsed { Parsed(false,reason,at,null) }
## Finite schema parser/checker helper.
export pure declaration(tokens: List[lexer.Token], at: Int, prior: List[Schema] = []) -> Parsed {
  return bad(at,"schema-header") when at+2>=tokens.len() or !type_name(tokens[at+1].lexeme) or tokens[at+1].tag != 0
  let form = tokens[at].lexeme
  let name = tokens[at+1].lexeme
  return bad(at,"reserved-schema") when name in ["Int","Bool","Bytes","List","Str","Error","Result","OptionalInt","ParsedInt","Ok","Err"]
  if form == "type" {
    return bad(at,"record-schema") when at+3>=tokens.len() or [t.lexeme for t in tokens[at+2..at+4]] != ["=","{"]
    let fs=fields_at(tokens,at+4,"}",false,prior)
    return bad(at,"record-fields") unless fs.ok and !fs.fields.is_empty()
    return Parsed(true,"",fs.next,Schema(name:,kind:"record",fields:fs.fields,variants:[]))
  }
  return bad(at,"schema-form") unless form in ["enum","error"]
  return bad(at,"variant-schema") unless tokens[at+2].lexeme == (if form=="enum" { "{" } else { "=" })
  var p=at+3
  var variants: List[Variant] = []
  while p<tokens.len() {
    if form=="enum" and tokens[p].lexeme=="}" {
      return bad(p,"empty-enum") when variants.is_empty()
      return Parsed(true,"",p+1,Schema(name:,kind:form,fields:[],variants:))
    }
    if tokens[p].tag in [14,15] { p+=1; continue }
    let variant=tokens[p].lexeme
    return bad(p,"variant-name") when !type_name(variant) or tokens[p].tag!=0 or variant in [v.name for v in variants] or variants.len()>=32
    p+=1
    var fs: List[Field] = []
    if p<tokens.len() and tokens[p].lexeme=="(" {
      let parsed=fields_at(tokens,p+1,")",form=="enum")
      return bad(p,"variant-fields") unless parsed.ok
      fs=parsed.fields
      p=parsed.next
    } else if form=="error" {
      fs=[Field(name:"message",kind:"Str")]
    }
    variants += [Variant(variant,fs)]
    if form=="error" {
      if p<tokens.len() and tokens[p].lexeme=="|" { p+=1;continue }
      return bad(p,"error-terminator") when p>=tokens.len() or tokens[p].tag!=15
      return Parsed(true,"",p+1,Schema(name:,kind:form,fields:[],variants:))
    }
    while p<tokens.len() and tokens[p].tag in [14,15] { p+=1 }
    if p<tokens.len() and tokens[p].lexeme=="," { p+=1;continue }
    return bad(p,"enum-separator") when p>=tokens.len() or tokens[p].lexeme!="}"
  }
  bad(p,"unterminated-schema")
}

# One fixed-row recurrence for validation and typed record-list strides.
type RecordShape = {depth: Int, rows: Int}
pure record_shape(all: List[Schema], index: Int, prior: List[RecordShape]) -> RecordShape? {
  let schema = all[index]
  return RecordShape(depth:0, rows:0) when schema.kind != "record"
  return null when schema.fields.is_empty() or schema.fields.len() > 16 or !schema.variants.is_empty()
  var depth = 1
  var rows = 0
  for j in range(schema.fields.len()) {
    let f = schema.fields[j]
    return null unless field_name(f.name) and field_at(schema.fields[..j], f.name) < 0
    rows += 1
    if !leaf(f.kind) {
      let child = find(all[..index], f.kind)
      return null when child < 0 or all[child].kind != "record"
      let child_depth = prior[child].depth + 1
      if child_depth > depth { depth = child_depth }
      rows += prior[child].rows
    }
    return null when depth > 4 or rows > 256
  }
  RecordShape(depth:, rows:)
}

## Exact canonical Stage1 field-row stride for a known validated record.
export pure record_rows(all: List[Schema], index: Int) -> Int? {
  return null when index < 0 or index >= all.len() or all[index].kind != "record"
  var shapes: List[RecordShape] = []
  for i in range(index + 1) {
    guard let shape = record_shape(all, i, shapes) else { return null }
    shapes += [shape]
  }
  shapes[index].rows
}

## Finite schema parser/checker helper.
export pure valid(all: List[Schema]) -> Bool {
  return false when all.len()>16
  var enum_names = []
  var shapes: List[RecordShape] = []
  for i in range(all.len()) {
    let s=all[i]
    return false unless type_name(s.name) and find(all[..i],s.name)<0 and s.kind in ["record","enum","error"] and s.name not in ["Int","Bool","Bytes","List","Str","Error","Result","OptionalInt","ParsedInt","Ok","Err"]
    guard let shape = record_shape(all, i, shapes) else { return false }
    shapes += [shape]
    if s.kind != "record" {
      return false when !s.fields.is_empty() or s.variants.is_empty() or s.variants.len()>32
      for j in range(s.variants.len()) {
        let v=s.variants[j]
        if s.kind=="enum" {
          return false when v.name in enum_names or v.name in ["Ok","Err"]
          enum_names += [v.name]
        }
        return false unless type_name(v.name) and v.name not in [x.name for x in s.variants[..j]] and v.fields.len()<=16
        for k in range(v.fields.len()) {
          let f=v.fields[k]
          return false when s.kind == "enum" and f.name != f"_{k}"
          return false unless leaf(f.kind) and field_name(f.name) and field_at(v.fields[..k],f.name)<0
        }
      }
    }
  }
  true
}
