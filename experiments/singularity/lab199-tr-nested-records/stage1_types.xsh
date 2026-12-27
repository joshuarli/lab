use pipeline
type Case = {id: Str, program: pipeline.Program, verify: Bool, cert: Bool}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
for case in cases {
  # Check-only owned fixtures. Never execute a provided Program.
  let verified = pipeline.verify_program(case.program)
  let certificate = pipeline.generate_init(case.program)
  let accepted = certificate != null
  let independent = if let proof = certificate { pipeline.verify_init(case.program, proof) } else { false }
  print json.encode({id: case.id, verified: verified, certificate: accepted, verified_init: independent})?
  assert verified == case.verify and accepted == case.cert and independent == case.cert, case.id
}
