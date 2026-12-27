use src.core.model
use src.parser.parser
proc main() [io, error] {
  # Existing exact exposed XTS forms/member fixtures, not new sealed tasks.
  for text in ["export interface A { get x(): number; get x(): number }", "export interface A { set x(v: number); set x(v: number) }", "export interface A { get x(): number; x: number }", "export interface A { get x(): number; set x(v: number) }", "export interface A { m(): void; m: number }"] {
    let parsed = parser.parse(model.Source(id: model.FileId(0), name: "members.ts", text: text))
    print f"{parsed.diagnostics.len()}"
    for diagnostic in parsed.diagnostics { print f"{diagnostic.code}:{diagnostic.span.start}" }
  }
}
