# Small independently selected parser text cases and inherited donor checks; no TypeScript execution.
use src.core.model
use src.emit.printer
use src.parser.parser

type Case = {id: Str, text: Str, required: Str}
type Emitted = {ok: Bool, code: Str, mappings: Str}
let cases = [
  Case(id: "plain", text: "const x = 2;", required: "ok"),
  Case(id: "word", text: "const x = yielding + 1;", required: "ok"),
  Case(id: "quoted", text: "const x = 'yield';", required: "ok"),
  Case(id: "arrow-name", text: "const f = yieldish => yieldish;", required: "ok"),
  Case(id: "generator-value", text: "function* f() { yield 1; yield* xs; }", required: "observe"),
  Case(id: "generator-newline", text: "function* f() { yield\nvalue; }", required: "observe"),
  Case(id: "generator-empty", text: "function* f() { yield; }", required: "observe"),
  Case(id: "escaped-yield", text: "function* f() { y\\u0069eld 1; }", required: "observe"),
  Case(id: "async-generator", text: "async function* f() { yield await a; }", required: "observe"),
  Case(id: "non-generator-word", text: "function f() { yield 1; }", required: "observe"),
  Case(id: "inherited-arrow-error", text: "function* f() { yield => 1 }\nexport {};\n", required: "TS1005"),
  Case(id: "inherited-unary-error", text: "function* f() {\n    <number> yield 0;\n}\n", required: "TS1109"),
  Case(id: "inherited-parenthesized", text: "function* f() { var x = (yield 0); }\nexport {};\n", required: "ok"),
  Case(id: "inherited-conditional", text: "function* f() { var x = 1 ? yield 1 : yield 2; }\nexport {};\n", required: "ok"),
]
pure category(kind: model.Category) -> Str {
  match kind { model.Syntax => "syntax", model.Semantic => "semantic", model.Unsupported => "unsupported", model.Internal => "internal" }
}
for c in cases {
  let parsed = parser.parse(model.Source(id: model.FileId(0), name: "test.ts", text: c.text))
  if c.required == "ok" { assert parsed.diagnostics.is_empty(), c.id }
  if c.required == "TS1005" {
    assert parsed.statements.is_empty() and parsed.diagnostics.len() == 1
    assert parsed.diagnostics[0].code == "TS1005" and parsed.diagnostics[0].message == "';' expected."
    assert parsed.diagnostics[0].span.start == 22
  }
  if c.required == "TS1109" {
    assert parsed.statements.is_empty() and parsed.diagnostics.len() == 1
    assert parsed.diagnostics[0].code == "TS1109" and parsed.diagnostics[0].message == "Expression expected."
    assert parsed.diagnostics[0].span == model.Span(start: 29, end: 34)
  }
  let emission = match printer.emit(parsed, false) {
    Ok(row) => Emitted(ok: true, code: row.code, mappings: row.mappings)
    Err(_) => Emitted(ok: false, code: "", mappings: "")
  }
  let diagnostics = [{category: category(d.category), code: d.code, message: d.message, start: d.span.start, end: d.span.end} for d in parsed.diagnostics]
  print (json.encode({id: c.id, statements: parsed.statements.len(), diagnostics: diagnostics, emission: emission, module_await: parsed.module_await, escaped_keywords: parsed.escaped_keywords, template_breaks: parsed.template_breaks, calls: parsed.calls.len(), checks: parsed.checks.len(), withheld: parsed.withheld.len(), directives: parsed.directives.len(), imports: parsed.import_types.len()})?)
}
