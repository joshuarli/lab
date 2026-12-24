##! A JavaScript install changes the node finding only.
use owned_command_selection as rule

const owned = "version = 1\nmaintainer = \"Tester\"\nprocedure = \"local\"\nowners = [\"laputa-systems\", \"joshuarli\"]\ninstall_manifest = \"state.json\"\n[not_applicable]\n[producers.\"laputa-systems/git-build\".commands]\ngit = { exempt = \"fixture\" }\n[producers.\"laputa-systems/python-build\".commands]\npython3 = { exempt = \"fixture\" }\n[producers.\"laputa-systems/node-build\".commands]\nnode = { exempt = \"fixture\" }\n[producers.\"joshuarli/gh\".commands]\ngh = { exempt = \"fixture\" }\n[producers.\"joshuarli/usr\"]\nbin = [\"bin\"]\n[producers.\"joshuarli/usr\".commands]\nbash = { exempt = \"fixture\" }\n"
const pins = "[actions.\"laputa-systems/buildlib\"]\nchannel = \"v0\"\nversion = \"v0.15.0\"\nsha = \"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\"\n"
const tools = "version = 1\n[tools.git]\nrepository = \"laputa-systems/git-build\"\ntag = \"v1\"\nproduct = \"git\"\nversion = \"1\"\n[tools.git.assets.x86_64-unknown-linux-musl]\nname = \"git.tar\"\nsize = 1\nsha256 = \"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\"\n[tools.cpython]\nrepository = \"laputa-systems/python-build\"\ntag = \"v1\"\nproduct = \"cpython\"\nversion = \"1\"\n[tools.cpython.assets.x86_64-unknown-linux-musl]\nname = \"python.tar\"\nsize = 1\nsha256 = \"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\"\n[tools.node]\nrepository = \"laputa-systems/node-build\"\ntag = \"v1\"\nproduct = \"node\"\nversion = \"1\"\n[tools.node.assets.x86_64-unknown-linux-musl]\nname = \"node.tar\"\nsize = 1\nsha256 = \"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\"\n"
const workflow = "on: pull_request\njobs:\n  verify:\n    runs-on: ubuntu-26.04\n    steps:\n      - uses: actions/checkout@aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n      - run: npm ci\n      - run: node -v\n      - run: echo setup && git status\n"

proc write(root: Path, name: Str, value: Str) {
  let file = root / name
  file.parent().mkdir()
  file.write_atomic(value)
  Ok()
}

test a_tool_after_another_command_is_still_not_reported [fs, process, env, error] {
  let temp = fs.tempdir()?
  defer { temp.close() }
  let base = temp.host_path()?
  let root = base / "repo"
  write(base, "fleet/policy/owned-tools.toml", owned)
  write(base, "fleet/policy/tools-lock.toml", tools)
  write(base, "fleet/policy/actions.toml", pins)
  write(root, ".github/workflows/ci.yml", workflow)
  let _ = run.text git -C $root init -q
  let _ = run.text git -C $root add .
  let _ = run.text git -C $root -c user.name=Test -c "user.email=test@example.com" commit -qm initial
  let rows = env ({REPOMOD_CATALOG: f"{base}/fleet/catalog.toml"}) { rule.check(root, "owner/repo", [])? }?
  let messages = [row.message for row in rows]
  assert messages.len() == 1 and "runs node before" in messages[0], messages.join("; ")
}
