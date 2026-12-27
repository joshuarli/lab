# Authoring-time transformation from exact LAB174 fixture/template, not candidate runtime.
import pathlib,json,re
src=pathlib.Path("/tmp/lab174-contracts/compare.xsh.in").read_text()
fixtures=json.loads(pathlib.Path("fixtures.json").read_text())
def q(v):return json.dumps(v,separators=(",",":"))
def entry(e):return f'Entry(key:{q(e["key"])},revision:{e["revision"]},size:{e["size"]},digest:{q(e["digest"])},readyAfter:{e["readyAfter"]})'
def request(r):return f'Request(key:{q(r["key"])},revision:{r["revision"]},size:{r["size"]},digest:{q(r["digest"])},attempt:{r["attempt"]},current:{r["current"]})'
data="["+ ",\n".join("Fixture(id:"+q(f["id"])+",catalog:["+ ",".join(map(entry,f["catalog"]))+"],requests:["+ ",".join(map(request,f["requests"]))+"])"
 for f in fixtures)+"]"
for p,v in [('CATALOG','LabCatalog'),('READ','LabRead'),('VERIFY','LabVerify'),('PLAN','LabPlan')]:src=src.replace("__"+p+"__",v)
src=src.replace('type Observed = {result: Result[Decision, Error]', '''type PrepareError = Union[LabCatalog, LabRead, LabVerify]
type PipelineError = Union[LabCatalog, LabRead, LabVerify, LabPlan]
type Observed = {result: Result[Decision, PipelineError]''')
before=src.split("pure lab_report(r:")[0]
before=before.replace('  Observed(result:lab_plan(verified,q),trace:trace)','''  match lab_plan(verified,q) {
    Ok(d) => Observed(result:Ok(d),trace:trace)
    Err(e) => Observed(result:Err(e),trace:trace)
  }''')
direct='''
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
'''
report_variant='''
pure lab_report(r: Result[Decision,PipelineError]) -> Report {
  match r {
    Ok(d) => lab_report_value(d.status,d.key,d.current,d.target,"","")
    Err(e) => {
      match e {
        LabCatalog.Missing {key} => lab_report_value("missing",key,0,0,"","")
        LabCatalog.Ambiguous {key,count} => lab_report_value("duplicate",key,count,0,"","")
        LabRead.Unavailable {key,attempt,readyAfter} => {
          if attempt < 2 { lab_report_value("retry",key,attempt+1,readyAfter,"","") } else { lab_report_value("defer",key,attempt,readyAfter,"","") }
        }
        LabRead.Stale {key,requested,actual} => lab_report_value("stale",key,requested,actual,"","")
        LabVerify.Size {key,expected,actual} => lab_report_value("size",key,expected,actual,"","")
        LabVerify.Digest {key,expected,actual} => lab_report_value("digest",key,0,0,expected,actual)
        LabPlan.Conflict {key,current,target} => lab_report_value("conflict",key,current,target,"","")
      }
    }
  }
}
'''
report_narrow='''
pure lab_report(r: Result[Decision,PipelineError]) -> Report {
  match r {
    Ok(d) => lab_report_value(d.status,d.key,d.current,d.target,"","")
    Err(e) => {
      match e {
        c is LabCatalog => {
          match c {
            LabCatalog.Missing {key} => lab_report_value("missing",key,0,0,"","")
            LabCatalog.Ambiguous {key,count} => lab_report_value("duplicate",key,count,0,"","")
          }
        }
        d is LabRead => {
          match d {
            LabRead.Unavailable {key,attempt,readyAfter} => {
              if attempt < 2 { lab_report_value("retry",key,attempt+1,readyAfter,"","") } else { lab_report_value("defer",key,attempt,readyAfter,"","") }
            }
            LabRead.Stale {key,requested,actual} => lab_report_value("stale",key,requested,actual,"","")
          }
        }
        v is LabVerify => {
          match v {
            LabVerify.Size {key,expected,actual} => lab_report_value("size",key,expected,actual,"","")
            LabVerify.Digest {key,expected,actual} => lab_report_value("digest",key,0,0,expected,actual)
          }
        }
        p is LabPlan => {
          match p {
            LabPlan.Conflict {key,current,target} => lab_report_value("conflict",key,current,target,"","")
          }
        }
      }
    }
  }
}
'''
# Retain authored functions and exact common fixture data in each arm.
observe_outer='''
let fixtures: List[Fixture] = __FIXTURES__
for f in fixtures {
  var reports: List[Str] = []
  var trace: List[Str] = []
  var saved: List[Observed] = []
  for q in f.requests { saved += [lab_one(f.catalog,q)] }
  for value in saved {
    let p = lab_report(value.result)
    reports += [f"{p.status}:{p.key}:{p.n}:{p.m}:{p.s}:{p.t}"]
    trace += value.trace
  }
  print f"{f.id}|{reports.join(",")}|{trace.join(",")}"
}
'''
direct_outer='''
let fixtures: List[Fixture] = __FIXTURES__
for f in fixtures {
  var reports: List[Str] = []
  var trace: List[Str] = []
  for q in f.requests {
    let result = lab_pipeline(f.catalog,q)
    let observed = lab_one(f.catalog,q)
    assert result == observed.result
    let p = lab_report(result)
    reports += [f"{p.status}:{p.key}:{p.n}:{p.m}:{p.s}:{p.t}"]
    trace += observed.trace
  }
  print f"{f.id}|{reports.join(",")}|{trace.join(",")}"
}
'''
generic_func='''
pure lab_batch(f, catalog, requests) {
  [f(catalog,q) for q in requests]
}
'''
generic_outer='''
let fixtures: List[Fixture] = __FIXTURES__
for f in fixtures {
  let saved = lab_batch(lab_pipeline,f.catalog,f.requests)
  var reports: List[Str] = []
  var trace: List[Str] = []
  var observed_results: List[Result[Decision,PipelineError]] = []
  for q in f.requests {
    let observed = lab_one(f.catalog,q)
    observed_results += [observed.result]
    trace += observed.trace
  }
  assert saved == observed_results
  for result in saved {
    let p = lab_report(result)
    reports += [f"{p.status}:{p.key}:{p.n}:{p.m}:{p.s}:{p.t}"]
  }
  print f"{f.id}|{reports.join(",")}|{trace.join(",")}"
}
'''
for name,code in [
 ("union-observed",before+report_variant+observe_outer),
 ("union-narrow",before+report_narrow+observe_outer),
 ("union-direct",before+direct+report_narrow+direct_outer),
 ("union-generic",before+direct+report_narrow+generic_func+generic_outer)
]:
 pathlib.Path(name+".xsh.in").write_text(code)
 pathlib.Path(name+".xsh").write_text(code.replace("__FIXTURES__",data))
# Direct propagation minimal controls, independent of any union report pattern.
# Reuse exact leaf functions and authored explicit union types.
probe_prefix=before[:before.index("pure lab_one(")]
probe_data='''
let catalog = [Entry(key:"a",revision:2,size:4,digest:"x",readyAfter:0)]
let good = Request(key:"a",revision:2,size:4,digest:"x",attempt:0,current:0)
let bad = Request(key:"a",revision:3,size:4,digest:"x",attempt:0,current:0)
let missing = Request(key:"z",revision:2,size:4,digest:"x",attempt:0,current:0)
'''
probe_direct=probe_prefix+direct+probe_data+'''
assert lab_pipeline(catalog,good) == Ok(Decision(status:"change",key:"a",current:0,target:2))
assert lab_pipeline(catalog,bad) == Err(LabRead.Stale(key:"a",requested:3,actual:2))
assert lab_pipeline(catalog,missing) == Err(LabCatalog.Missing(key:"z"))
print "direct union propagation"
'''
pathlib.Path("probe-direct.xsh").write_text(probe_direct)
# Capture checked fixed lexical immutable catalog in named pure callable.
probe_capture=probe_prefix+direct+probe_data+'''
pure lab_fixed(q: Request) -> Result[Decision,PipelineError] { lab_pipeline(catalog,q) }
pure lab_collect(f, requests) { [f(q) for q in requests] }
let saved = lab_collect(lab_fixed,[good,bad,missing])
assert saved == [lab_pipeline(catalog,good),lab_pipeline(catalog,bad),lab_pipeline(catalog,missing)]
print "captured generic union results"
'''
pathlib.Path("probe-capture.xsh").write_text(probe_capture)
# Closed family after a specific variant recover; test whether the current
# family type still requires the consumed variant in exhaustive matching.
probe_optional=probe_prefix+'''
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
'''
pathlib.Path("probe-optional.xsh").write_text(probe_optional)
# Exclude Read family from explicit prepare signature but propagate read failure.
probe_narrow=probe_prefix+'''
pure lab_bad(catalog: List[Entry], q: Request) -> Result[Entry,Union[LabCatalog,LabVerify]] {
  let e = lab_lookup(catalog,q.key)?
  let observed = lab_read(e,q)?
  let verified = lab_verify(observed,q)?
  Ok(verified)
}
'''
pathlib.Path("probe-narrow.xsh").write_text(probe_narrow)
