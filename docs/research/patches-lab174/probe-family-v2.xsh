error LabProbeCatalog = Missing(key: Str) | Ambiguous(key: Str, count: Int)
pure lab_recover(r: Result[Int,LabProbeCatalog]) -> Int {
  match r {
    Ok(value) => value
    Err(e) => {
      match e {
        LabProbeCatalog.Missing {key} => 0
        LabProbeCatalog.Ambiguous {key,count} => count
      }
    }
  }
}
assert lab_recover(Err(LabProbeCatalog.Missing(key:"x"))) == 0
assert lab_recover(Err(LabProbeCatalog.Ambiguous(key:"x",count:2))) == 2
print "family exhaustive"
