# Pure fictional catalog values only; no actual repository/source/file API.
type Entry = {key: Str, revision: Int, size: Int, digest: Str, readyAfter: Int}
type Request = {key: Str, revision: Int, size: Int, digest: Str, attempt: Int, current: Int}
type Decision = {status: Str, key: Str, current: Int, target: Int}
type Report = {status: Str, key: Str, n: Int, m: Int, s: Str, t: Str}
type Fixture = {id: Str, catalog: List[Entry], requests: List[Request]}
error LabCatalog = Missing(key: Str) | Ambiguous(key: Str, count: Int)
error LabRead = Unavailable(key: Str, attempt: Int, readyAfter: Int) | Stale(key: Str, requested: Int, actual: Int)
error LabVerify = Size(key: Str, expected: Int, actual: Int) | Digest(key: Str, expected: Str, actual: Str)
error LabPlan = Conflict(key: Str, current: Int, target: Int)
type PrepareError = Union[LabCatalog, LabRead, LabVerify]
type PipelineError = Union[LabCatalog, LabRead, LabVerify, LabPlan]
type Observed = {result: Result[Decision, PipelineError], trace: List[Str]}
pure lab_lookup(catalog: List[Entry], key: Str) -> Result[Entry, LabCatalog] {
  var matching: List[Entry] = []
  for e in catalog { if e.key == key { matching += [e] } }
  if matching.is_empty() { return Err(LabCatalog.Missing(key:key)) }
  if matching.len() > 1 { return Err(LabCatalog.Ambiguous(key:key,count:matching.len())) }
  for e in matching { return Ok(e) }
  Err(LabCatalog.Missing(key:key))
}
pure lab_read(e: Entry, q: Request) -> Result[Entry, LabRead] {
  if q.attempt < e.readyAfter { return Err(LabRead.Unavailable(key:q.key,attempt:q.attempt,readyAfter:e.readyAfter)) }
  if q.revision != e.revision { return Err(LabRead.Stale(key:q.key,requested:q.revision,actual:e.revision)) }
  Ok(e)
}
pure lab_verify(e: Entry, q: Request) -> Result[Entry, LabVerify] {
  if q.size != e.size { return Err(LabVerify.Size(key:q.key,expected:q.size,actual:e.size)) }
  if q.digest != e.digest { return Err(LabVerify.Digest(key:q.key,expected:q.digest,actual:e.digest)) }
  Ok(e)
}
pure lab_plan(e: Entry, q: Request) -> Result[Decision, LabPlan] {
  if q.current > e.revision { return Err(LabPlan.Conflict(key:q.key,current:q.current,target:e.revision)) }
  let status = if q.current == e.revision { "current" } else { "change" }
  Ok(Decision(status:status,key:q.key,current:q.current,target:e.revision))
}

pure lab_prepare(catalog: List[Entry], q: Request) -> Result[Entry,PrepareError] {
  let e = lab_lookup(catalog,q.key)?
  let observed = lab_read(e,q)?
  let verified = lab_verify(observed,q)?
  Ok(verified)
}
pure lab_pipeline(catalog: List[Entry], q: Request) -> Result[Decision,PipelineError] {
  let verified = lab_prepare(catalog,q)?
  let d = lab_plan(verified,q)?
  Ok(d)
}

let catalog = [Entry(key:"a",revision:2,size:4,digest:"x",readyAfter:0)]
let good = Request(key:"a",revision:2,size:4,digest:"x",attempt:0,current:0)
let bad = Request(key:"a",revision:3,size:4,digest:"x",attempt:0,current:0)
let missing = Request(key:"z",revision:2,size:4,digest:"x",attempt:0,current:0)

pure lab_fixed(q: Request) -> Result[Decision,PipelineError] { lab_pipeline(catalog,q) }
pure lab_collect(f, requests) { [f(q) for q in requests] }
let saved = lab_collect(lab_fixed,[good,bad,missing])
assert saved == [lab_pipeline(catalog,good),lab_pipeline(catalog,bad),lab_pipeline(catalog,missing)]
print "captured generic union results"
