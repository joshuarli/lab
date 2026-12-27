use src.core.model
use src.parser.parser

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
}

proc main() [io, error] {
  for name in ["constants.ts", "index.ts", "internal.ts", "restoreAll.ts", "spy.ts", "spyOn.ts", "utils.ts"] {
    let text = fp"tests/external/tinyspy/src/{name}".read_text()?
    parse_one(name, text)
  }
  # Exact existing XTS tests/forms refusals and LAB16 exposed parser cases.
  let controls = ["interface A { a: 1; a: 1 }\nexport {};", "interface A { a: 1; b: 2; a(): void }\nexport {};", "interface A { a: 1; \"a\": 1 }\nexport {};", "interface A { [x: string]: 1; [y: string]: 1 }\nexport {};", "export interface A { get x(): number; get x(): number }", "export interface A { set x(v: number); set x(v: number) }", "export interface A { get x(): number; x: number }", "export interface A { get x(): number; set x(v: number) }", "export interface A { m(): void; m: number }"]
  for i, control in controls { parse_one(f"members-{i}.ts", control) }
}
