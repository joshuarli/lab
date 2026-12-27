use pipeline

type Case = {id: Str, source: Str, oracle: Str}
let rows=json.read(fp"{args[0]}")?.require(List[Case])?
var held=0
for row in rows {
  if row.oracle=="hold" {
    let p=pipeline.compile(row.source)
    assert !p.admitted and p.functions.is_empty() and !p.reason.is_empty(),row.id
    held+=1
  }
}
print f"original holds={held}: all invalid enum declarations explicitly refused"
