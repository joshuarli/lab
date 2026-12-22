##! Reference control for release checksum publication.

## Stage the complete list before replacing its destination.
export proc write_sha256sums(directory: Path, name: Str) -> Result[Path, Error] {
  let children = fs.children(directory)? |> sort-by .name |> collect()
  let lines: List[Str] = collect {
    for child in children {
      if child.name == name { continue }
      if child.kind != "file" or "\n" in child.name or "\\" in child.name { fail "invalid asset" }
      let digest = hash.sha256(child.path)?.hex()
      yield f"{digest}  {child.name}\n"
    }
  }
  if lines.is_empty() { fail "empty directory" }
  let dest = directory / name
  let staged = fs.temp_sibling(dest)?
  defer staged.remove(missing_ok: true)
  staged.write(lines.join(separator: ""))
  fs.fsync(staged)?
  staged.chmod(0o644)?
  staged.rename(to: dest, overwrite: true)?
  Ok(dest)
}
