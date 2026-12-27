# Isolated proof fixture; no input path, only fresh cwd scratch.
proc displaced(base: Path) [fs, error] -> Result[Int, Error] {
  let root = fs.tempdir_in(base)?
  defer { root.close()? }
  let cached = root.host_path()?
  root.write(p"owned-marker", "original")
  fp"{base}/registry".write(cached.name())
  fs.rename_noreplace(cached, fp"{base}/moved")
  cached.mkdir()
  fp"{cached}/sentinel".write("replacement")
  7
}
let base = p"./scratch"
assert !base.exists()?
base.mkdir()
let result = displaced(base)
match result {
  Ok(value) => print "result=Ok(${value})"
  Err(problem) => print "result=Err"
}
let cached = fp"{base}/{fp"{base}/registry".read_text()?}"
assert fp"{cached}/sentinel".read_text()? == "replacement"
assert fp"{base}/moved/owned-marker".read_text()? == "original"
print "both private identities preserved"
let _ = result?
