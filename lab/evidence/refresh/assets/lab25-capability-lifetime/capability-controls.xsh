# Confined test only: caller creates fresh private cwd; all names under ./scratch.
proc write_explicit(base: Path, leaf: RelPath) [fs, error] -> Result[Unit, Error] {
  let root = fs.open_root(base)?
  defer { root.close()? }
  root.write_atomic(leaf, b"payload", mode: 0o640, replace: "regular_or_absent")
}
proc write_lexical(base: Path, leaf: RelPath) [fs, error] -> Result[Unit, Error] {
  let root = fs.open_root(base)?
  root.write_atomic(leaf, b"payload", mode: 0o640, replace: "regular_or_absent")
}
proc write_with(base: Path, leaf: RelPath) [fs, error] -> Result[Unit, Error] {
  with root = fs.open_root(base)? {
    root.write_atomic(leaf, b"payload", mode: 0o640, replace: "regular_or_absent")?
  }
}

proc prepare_owned(root: FsRoot, base: Path, replace: Bool) [fs, error] {
  let cached = root.host_path()?
  root.write(p"owned-marker", "original")
  fp"{base}/registry".write(cached.name())
  if replace {
    fs.rename_noreplace(cached, fp"{base}/moved")
    cached.mkdir()
    fp"{cached}/sentinel".write("replacement")
  }
}
proc raw_cleanup(base: Path, replace: Bool, body_fail: Bool) [fs, error] -> Result[Int, Error] {
  let parent = fs.open_root(base)?
  let staging = parent.tempdir(prefix: ".publish-")?
  let staging_path = staging.host_path()?
  defer staging_path.remove()
  prepare_owned(staging, base, replace)
  if body_fail { fail "body-first" }
  7
}
proc lexical_cleanup(base: Path, replace: Bool, body_fail: Bool) [fs, error] -> Result[Int, Error] {
  let parent = fs.open_root(base)?
  let staging = parent.tempdir(prefix: ".publish-")?
  prepare_owned(staging, base, replace)
  if body_fail { fail "body-first" }
  7
}
proc explicit_cleanup(base: Path, replace: Bool, body_fail: Bool) [fs, error] -> Result[Int, Error] {
  let parent = fs.open_root(base)?
  let staging = parent.tempdir(prefix: ".publish-")?
  defer staging.close()?
  prepare_owned(staging, base, replace)
  if body_fail { fail "body-first" }
  7
}
proc with_cleanup(base: Path, replace: Bool, body_fail: Bool) [fs, error] -> Result[Int, Error] {
  let parent = fs.open_root(base)?
  with staging = parent.tempdir(prefix: ".publish-")? {
    prepare_owned(staging, base, replace)
    if body_fail { fail "body-first" }
    7
  }
}
proc lexical_lock(base: Path) [fs, error] {
  let held = fs.lock(fp"{base}/lock")?
  assert fs.lock(fp"{base}/lock", nonblocking: true) is Err(_)
}
proc scoped_lock(base: Path) [fs, error] {
  with held = fs.lock(fp"{base}/lock")? {
    assert fs.lock(fp"{base}/lock", nonblocking: true) is Err(_)
  }
}

let base = p"./scratch"
assert !base.exists()?
base.mkdir()
fp"{base}/unrelated".write("unrelated")
let mode = args[0]
if mode == "writes" {
  fp"{base}/blocked".mkdir()
  write_explicit(base, p"explicit")?
  write_lexical(base, p"lexical")?
  write_with(base, p"with")?
  for name in ["explicit", "lexical", "with"] {
    let path = fp"{base}/{name}"
    assert path.read_bytes()? == b"payload"
    assert fs.stat(path)?.mode % 512 == 0o640
  }
  let a = write_explicit(base, p"blocked")
  let b = write_lexical(base, p"blocked")
  let c = write_with(base, p"blocked")
  match a {
    Ok(_) => assert false
    Err(first) => {
      match b {
        Ok(_) => assert false
        Err(second) => assert second.message == first.message and second.errno == first.errno
      }
      match c {
        Ok(_) => assert false
        Err(third) => assert third.message == first.message and third.errno == first.errno
      }
      print "all body errors matched"
    }
  }
  print "write bytes/mode and failure matched"
} else if mode == "deadline" {
  let outcome = within 100ms {
    with root = fs.tempdir_in(base)? {
      let cached = root.host_path()?
      root.write(p"marker", "live")
      fp"{base}/registry".write(cached.name())
      defer { print "defer-live=${root.read_text(p"marker")?}" }
      time.sleep(30s)
      print "unexpected completed"
    }
  }
  assert outcome is Err(is Timeout)
  let cached = fp"{base}/{fp"{base}/registry".read_text()?}"
  assert !cached.exists()?
  print "caught Timeout; scope removed owned root"
} else if mode == "lock" {
  lexical_lock(base)
  with reacquired = fs.lock(fp"{base}/lock", nonblocking: true)? {
    print "lexical released"
  }
  scoped_lock(base)
  with reacquired = fs.lock(fp"{base}/lock", nonblocking: true)? {
    print "with released"
  }
} else if mode == "alias" {
  let root = fs.open_root(base)?
  let alias = root
  root.close()
  match alias.exists(p".") {
    Ok(_) => assert false
    Err(failure) => print "alias invalid: ${failure.message}"
  }
} else {
  let replace = args[1] == "replace"
  let body_fail = args[2] == "fail"
  let outcome = match mode {
    "raw" => raw_cleanup(base, replace, body_fail)
    "lexical" => lexical_cleanup(base, replace, body_fail)
    "explicit" => explicit_cleanup(base, replace, body_fail)
    "with" => with_cleanup(base, replace, body_fail)
    else => { assert false; Ok(0) }
  }
  match outcome {
    Ok(value) => print "result=Ok(${value})"
    Err(problem) => print "result=Err;body-first=${"body-first" in problem.message}"
  }
  let cached = fp"{base}/{fp"{base}/registry".read_text()?}"
  let original = fp"{base}/moved/owned-marker"
  let sentinel = fp"{cached}/sentinel"
  let old_good = (original.read_text() ?? "") == "original"
  let sentinel_good = (sentinel.read_text() ?? "") == "replacement"
  assert fp"{base}/unrelated".read_text()? == "unrelated"
  print "moved-original=${old_good};replacement=${sentinel_good};cached-exists=${cached.exists()?};unrelated=true"
  let _ = outcome?
}
