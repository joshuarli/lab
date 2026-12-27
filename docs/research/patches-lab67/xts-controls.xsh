use src.core.model
use src.parser.parser

type Row = {source: Str, code: Str, start: Int}
for row in [
  Row(source: "export interface A { a: number; a: string }", code: "TS2300", start: 21),
  Row(source: "export interface A { [k: string]: number; [j: string]: number }", code: "TS2374", start: 21),
  Row(source: "export public import a = x.c;\nexport {};\n", code: "TS1044", start: 7)
] {
  if row.code == "TS1044" {
    let parsed = parser.parse(model.Source(id: model.FileId(0), name: "forms.ts", text: row.source), checking: true)
    assert parsed.diagnostics.is_empty() and parsed.checks.len() == 1
    assert parsed.checks[0].code == row.code and parsed.checks[0].span.start == row.start
  } else {
    let parsed = parser.parse(model.Source(id: model.FileId(0), name: "forms.ts", text: row.source))
    assert !parsed.diagnostics.is_empty()
    assert parsed.diagnostics[0].code == row.code and parsed.diagnostics[0].span.start == row.start
  }
  print f"{row.code}:{row.start}"
}
