use lexer
use parser

type ExpectedToken = {tag: Int, keyword: Int, start: Int, end: Int, text: Str}
type Case = {id: Int, source: Str, groups: List[Str], tokens: List[ExpectedToken], oracle: Str, why: Str, tree: List[parser.Node]}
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
var mixed_controls = 0
var left_controls = 0
var nodes = 0
var group_spans = 0
for case in cases {
  let got = parser.parse_expression(case.source)
  if !got.admitted and (!got.nodes.is_empty() or got.reason == "") { partial += 1; errors += 1 }
  if case.oracle == "hold" {
    held += 1
    if got.admitted { held_accepted += 1 }
    continue
  }
  if case.oracle == "refuse" {
    refused += 1
    if got.admitted { wrong_admission += 1; errors += 1; print f"wrong admission {case.id}:{case.why}" }
    continue
  }
  accepted += 1
  if !got.admitted {
    false_refusal += 1
    errors += 1
    print f"false refusal {case.id}:{got.reason}"
    continue
  }
  let scan = lexer.lex_flat(case.source)
  let tokens = [ExpectedToken(tag: t.tag, keyword: t.keyword, start: t.start, end: t.end, text: t.lexeme) for t in scan.tokens if t.tag != 53]
  if !scan.admitted or tokens != case.tokens or !scan.diagnostics.is_empty() {
    token_diff += 1
    errors += 1
    print f"token mismatch {case.id}"
  }
  if got.nodes != case.tree {
    shape_diff += 1
    errors += 1
    if "mixed-arithmetic" in case.groups { mixed_controls += 1 }
    if "left-chain" in case.groups { left_controls += 1 }
    print f"tree mismatch {case.id}"
  } else {
    nodes += got.nodes.len()
    group_spans += [item for item in got.nodes if item.group_start >= 0].len()
  }
}
print f"cases={cases.len()} qualified={accepted} refusals={refused} held={held} held_accepted={held_accepted} nodes={nodes} group_spans={group_spans} errors={errors} token_diff={token_diff} shape_diff={shape_diff} false_refusal={false_refusal} wrong_admission={wrong_admission} partial={partial} mixed_controls={mixed_controls} left_controls={left_controls}"
exit 1 unless errors == 0
