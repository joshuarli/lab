use pipeline
type Mutation = {id: Str, program: pipeline.Program, want: Bool, current_expected: Bool}
let mutations = json.read(fp"{args[0]}")?.require(List[Mutation])?
for item in mutations {
  assert pipeline.verify_program(item.program) == item.current_expected
  let candidate = pipeline.generate_init(item.program)
  var accepted = false
  if let certificate = candidate {
    accepted = pipeline.verify_init(item.program, certificate)
  }
  assert accepted == item.want
  print f"{item.id}: old={item.current_expected}, certificate={accepted}"
  if item.id in ["unknown-dead", "hidden-handler"] {
    # The original verifier did not visit hidden opcodes. A fabricated
    # reached=true row may not lend authority to dead code.
    let fn = item.program.functions[0]
    let fake = pipeline.InitCertificate([[pipeline.InitRow(true, [false for _ in range(fn.slots)]) for _ in range(fn.code.len())]])
    assert !pipeline.verify_init(item.program, fake)
    print "forged-dead certificate rejected"
  }
  if accepted {
    guard let certificate = candidate else { exit 1 }
    var missing = certificate
    missing.functions = []
    assert !pipeline.verify_init(item.program, missing)
    var short = certificate
    short.functions[0][0].initialized = []
    # Empty slot row may already be correct; dimension mutant when nonempty.
    if certificate.functions[0][0].initialized.len() > 0 {
      assert !pipeline.verify_init(item.program, short)
      var forged = certificate
      let first_local = item.program.functions[0].params.len()
      if first_local < certificate.functions[0][0].initialized.len() {
        forged.functions[0][0].initialized[first_local] = true
        assert !pipeline.verify_init(item.program, forged)
      }
    }
    var unreachable = certificate
    unreachable.functions[0][0].reached = false
    assert !pipeline.verify_init(item.program, unreachable)
  }
}
