use function_parser

type ExpectedToken = {tag: Int, keyword: Int, start: Int, end: Int, text: Str}
type Case = {id: Int, source: Str, oracle: Str, why: Str, tokens: List[ExpectedToken], expected: function_parser.Function?}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
var accepted = 0
var refused = 0
var held = 0
var held_accepted = 0
var errors = 0
var token_diff = 0
var shape_diff = 0
var false_refusal = 0
var wrong_admission = 0
var partial = 0
var statements = 0
var nodes = 0
for case in cases {
  let got = function_parser.parse_function(case.source)
  if !got.admitted and (got.declaration != null or !got.tokens.is_empty() or got.reason == "") { partial += 1; errors += 1 }
  if case.oracle == "hold" { held += 1; if got.admitted { held_accepted += 1 }; continue }
  if case.oracle == "refuse" {
    refused += 1
    if got.admitted { wrong_admission += 1; errors += 1; print f"wrong admission {case.id}:{case.why}" }
    continue
  }
  accepted += 1
  if !got.admitted { false_refusal += 1; errors += 1; print f"false refusal {case.id}:{got.reason}"; continue }
  let tokens = [ExpectedToken(tag: t.tag, keyword: t.keyword, start: t.start, end: t.end, text: t.lexeme) for t in got.tokens]
  if tokens != case.tokens { token_diff += 1; errors += 1; print f"token mismatch {case.id}" }
  if got.declaration != case.expected { shape_diff += 1; errors += 1; print f"function shape mismatch {case.id}" } else if let declaration = got.declaration {
    statements += declaration.statements.len()
    for s in declaration.statements { nodes += s.tree.len() }
  }
}
print f"cases={cases.len()} qualified={accepted} refusals={refused} held={held} held_accepted={held_accepted} statements={statements} nodes={nodes} errors={errors} token_diff={token_diff} shape_diff={shape_diff} false_refusal={false_refusal} wrong_admission={wrong_admission} partial={partial}"
exit 1 unless errors == 0
