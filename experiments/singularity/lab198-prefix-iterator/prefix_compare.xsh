use numeric
type Case = {id: Str, source: Str, offset: Int, suffix: Str, want: Bool}
let cases = json.read(fp"{args[0]}")?.require(List[Case])?
for case in cases {
  let got = numeric.prefix_at(case.source, case.offset, case.suffix)
  assert got == case.want, case.id
  print json.encode({id: case.id, actual: got})?
}
