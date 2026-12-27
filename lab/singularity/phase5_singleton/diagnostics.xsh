use src.core.model
use src.parser.parser
use src.emit.printer

pure category(value: model.Category) -> Str {
  match value {
    model.Syntax => "Syntax"
    model.Semantic => "Semantic"
    model.Unsupported => "Unsupported"
    model.Internal => "Internal"
  }
}

proc report(label: Str, diagnostics: List[model.Diagnostic]) [io, error] {
  print (json.encode({label: label, items: [{category: category(d.category), code: d.code, message: d.message, file: d.file.index, start: d.span.start, end: d.span.end} for d in diagnostics]})?)
}

pure declared_type(text: Str) -> model.SignatureType? {
  let parsed = parser.parse(model.Source(id: model.FileId(7), name: "shape.d.ts", text: "type X = " + text + ";"))
  return null unless parsed.diagnostics.is_empty() and parsed.statements.len() == 1
  if let .TypeAlias(alias) = parsed.statements[0].kind { alias.target } else { null }
}

proc parse_one(name: Str, text: Str) [io, error] {
  let parsed = parser.parse(model.Source(id: model.FileId(7), name:, text:))
  print (json.encode({name: name, statements: parsed.statements.len(), escaped: parsed.escaped_keywords, module_await: parsed.module_await, template_breaks: parsed.template_breaks})?)
  report("diagnostics", parsed.diagnostics)
  report("withheld", parsed.withheld)
  report("checks", parsed.checks)
  if let Ok(output) = printer.emit(parsed, false) {
    print (json.encode({emitted: true, code: output.code, mappings: output.mappings})?)
  } else {
    print (json.encode({emitted: false})?)
  }
}

proc main() [io, error] {
  # Explicit AST shapes, not merely JS emitter equality (type aliases erase).
  let a = model.NamedType(["A"], [])
  let b = model.NamedType(["B"], [])
  let k = model.NamedType(["K"], [])
  assert declared_type("A") == a
  assert declared_type("| A") == model.UnionType([a])
  assert declared_type("& B") == model.IntersectionType([b])
  assert declared_type("A | B") == model.UnionType([a,b])
  assert declared_type("A & B") == model.IntersectionType([a,b])
  assert declared_type("| A & B | K & keyof A") == model.UnionType([model.IntersectionType([a,b]),model.IntersectionType([k,model.KeyOf(a)])])
  assert declared_type("A | (B)") == model.UnionType([a,model.ParenthesizedType(b)])
  assert declared_type("A[]") == model.ArrayType(a)
  print "eight exact type shape controls passed"
  for name in ["constants.ts", "index.ts", "internal.ts", "restoreAll.ts", "spy.ts", "spyOn.ts", "utils.ts"] {
    let text = fp"tests/external/tinyspy/src/{name}".read_text()?
    parse_one(name, text)
  }
  let controls = [
    "type X = A;", "type X = | A;", "type X = & B;", "type X = A | B;", "type X = A & B;",
    "type X = | A & B | K & keyof A;", "type X = A | (B);", "type X = A[];",
    "export let test = (x: any, y: any) => x as X || y as Y && (x as Value).ok",
    "type X = A &", "type X = &", "type X = A && B", "type X = A || B", "type X = A & | B", "type X = A |", "type X = A | | B",
    "type T = string | (x: number) => void;\n", "type T = string & (x: number) => void;\n",
    "type T = string | new () => void;\n", "type T = string & new () => void;\n", "type T = string | abstract new () => void;\n",
    "type T = string | <T>(x: T) => T;\n", "type T = string | (() => void);\n", "type T = () => void;\n",
    "const x = foo<A | ?>(1);\n", "type X = keyof A[K] | B extends keyof.C ? A : B;", "type X = | A | B | K;", "type X = & A & B & K;"]
  for i, control in controls { parse_one(f"union-{i}.ts", control) }
}
