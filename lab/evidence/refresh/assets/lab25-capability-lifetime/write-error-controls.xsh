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

let base = p"./scratch"
assert !base.exists()?
base.mkdir()
fp"{base}/blocked".mkdir()
let result = match args[0] {
  "explicit" => write_explicit(base, p"blocked")
  "lexical" => write_lexical(base, p"blocked")
  "with" => write_with(base, p"blocked")
  else => { assert false; Ok() }
}
let _ = result?
