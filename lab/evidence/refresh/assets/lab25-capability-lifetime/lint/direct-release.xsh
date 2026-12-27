proc inspect(dir: Path) [fs, error] -> Result[Bool] {
  let root = fs.open_root(dir)?
  root.close()
  root.exists(p".")
}
print inspect(p".")?
