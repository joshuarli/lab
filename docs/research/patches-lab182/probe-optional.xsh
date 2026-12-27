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

pure lab_optional(catalog: List[Entry],key: Str) -> Result[Entry,LabCatalog] {
  match lab_lookup(catalog,key) {
    Ok(e) => Ok(e)
    Err(e) => {
      match e {
        LabCatalog.Missing {key} => Ok(Entry(key:key,revision:0,size:0,digest:"",readyAfter:0))
        LabCatalog.Ambiguous {key,count} => Err(LabCatalog.Ambiguous(key:key,count:count))
      }
    }
  }
}
pure lab_inspect(r: Result[Entry,LabCatalog]) -> Int {
  match r {
    Ok(e) => e.revision
    Err(e) => {
      match e {
        LabCatalog.Ambiguous {key,count} => count
      }
    }
  }
}
print lab_inspect(lab_optional([],"x"))
