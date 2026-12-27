proc inspect(dir: Path) [fs, error] -> Result[Bool] {
  let root = fs.open_root(dir)?
  root.exists(p".")
}
print inspect(p".")?
