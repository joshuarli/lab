## Read-only direct count of actual production entry Parsed and Bound objects.
use src.core.model
use src.parser.parser
use src.checker.binder

for arg in args {
  let path = Path(arg)
  let text = path.read_text()?
  let source = model.Source(id: model.FileId(0),name: "main.ts",text:)
  let parsed = parser.parse_checked(source)
  let bound = binder.bind(parsed.parsed)
  var declarations = 0
  for item in bound.symbols.values() { declarations += item.declarations.len() }
  print (json.encode({input: arg, bytes: text.byte_len(), statements: parsed.parsed.statements.len(),
    parse_diagnostics: parsed.parsed.diagnostics.len(), entry_diagnostics: parsed.entry.len(),
    checks: parsed.parsed.checks.len(), calls: parsed.parsed.calls.len(), directives: parsed.parsed.directives.len(),
    import_types: parsed.parsed.import_types.len(), symbols: bound.symbols.len(), declarations: declarations,
    binder_diagnostics: bound.diagnostics.len(), values: bound.values.len(), types: bound.types.len()})?)
}
