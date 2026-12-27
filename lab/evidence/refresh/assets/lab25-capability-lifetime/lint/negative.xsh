proc inspect(dir: Path) [fs, error] -> Result[Bool] {
  let root = fs.open_root(dir)?
  defer { print "prior" }
  defer root.close()
  let alias = root
  alias.exists(p".")
}
print inspect(p".")?
