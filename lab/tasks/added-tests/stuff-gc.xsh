##! A catalogued checkout is protected inside an owner directory that is itself a checkout.

use fleet.intent
use gc

test catalogued_checkout_inside_an_owner_checkout_is_protected [fs, process, env, error] {
  let temp = fs.tempdir()?
  let root = temp.host_path()?
  let owner = fp"{root}/acme"
  let managed = fp"{owner}/tool"
  let _ = run.text git init -q $owner
  let _ = run.text git -C $owner -c user.name=Test -c "user.email=test@example.com" commit --allow-empty -qm initial
  managed.mkdir()
  fp"{managed}/file".write_atomic("keep")
  let data: intent.Object = {
    workspace: {root: f"{root}", personal_owner: "owner"},
    repos: {acme: {tool: ["tool"]}},
    overrides: {},
    policy: {},
    archived: {},
  }
  env ({REPOMOD_ROOT: f"{root}"}) {
    let rows = gc.collect(data, false, true, 2)?
    assert fp"{managed}/file".exists()?, "the catalogued checkout was removed"
    assert [row.action for row in rows if row.repository in ["acme", "acme/tool"]].is_empty()
  }?
}
