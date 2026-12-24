##! Ignored directories are skipped in a checkout that has a submodule.
use registry_sources

pure policy() -> registry_sources.Policy {
  registry_sources.Policy(
    enforce: true,
    cargo_source: "sparse+https://cargo.example/index/",
    cargo_native: "registry+https://cargo.example/index",
    npm_registry: "https://npm.example/",
    python_index: "https://pypi.example/simple",
    npm_allowed: [],
    artifact_mirror: "https://mirror.example",
    artifact_alpine: "https://alpine.example",
  )
}

proc write(root: Path, name: Str, text: Str) {
  let path = root / name
  path.parent().mkdir()
  path.write(text)
  Ok(())
}

test ignored_directories_are_skipped_beside_a_submodule [fs, process, error] {
  let temp = fs.tempdir()?
  let root = temp.host_path()?
  let module = root / "module"
  write(root, ".gitignore", "/dist/\n")
  write(root, "dist/work/Cargo.lock", "version = 3\n")
  write(root, "Cargo.lock", "version = 3\n")
  write(module, "src/file", "data")
  let _ = run.text git -C $root init -q
  let _ = run.text git -C $module init -q
  let _ = run.text git -C $module add .
  let _ = run.text git -C $module -c user.name=Test -c "user.email=test@example.com" commit -qm initial
  let _ = run.text git -C $root -c "advice.addEmbeddedRepo=false" add module
  assert (run.text git -C $root ls-files --stage module).starts_with("160000 ")
  let rows = registry_sources.check(root, "owner/repo", [], [], policy())?
  let files = [row.file ?? "" for row in rows]
  assert ! files.is_empty()
  assert [file for file in files if file.starts_with("dist/")].is_empty(), files.join(" ")
}
