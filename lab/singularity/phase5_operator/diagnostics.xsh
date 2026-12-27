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
  for name in ["constants.ts", "index.ts", "internal.ts", "restoreAll.ts", "spy.ts", "spyOn.ts", "utils.ts"] {
    let text = fp"tests/external/tinyspy/src/{name}".read_text()?
    parse_one(name, text)
  }
  # Exact existing accepted and refused forms plus branch-contained regression controls.
  let expressions = [
    "declare const a: number;\nfunction foo<T>(_x: T) {}\nconst b = foo<<T>(x: T) => number>(() => 1);\n",
    "var x = <<T>(x: T) => T>f;\nexport {};",
    "f<number>?.g;\n",
    "a?.b?.[c]?.(1);\nexport {};\n",
    "const x = f<number>(0).g[0]();",
    "const x = f?.<number>(0);",
    "const x = f?.1 : 2;",
    "const x = f?.g<number>().h[0] << n;",
    "const x = f<number>(0) < n;",
    "const x = f << n;",
    "const x = arr[0] < n;",
    "const x = f[0] << n;",
    "const x = f! < n;",
    "const x = new F<number>().v << n;",
    "const x = f<T>(g)<h;",
    "const x = f<;",
    "const x = f<<;",
    "const x = f<T",
    "const x = f?.<;",
    "const x = f<<T>(x:T)=>T>(;"]
  for i, expression in expressions { parse_one(f"operator-{i}.ts", expression) }
}
