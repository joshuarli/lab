##! Exercise the missing-TMPDIR case from Buildlib 3eb4747c through the public readiness module.

use readiness

test native_reporter_with_missing_tmpdir { |ctx|
  let room = ctx.temp_root
  (room / "buildlib.toml").write("""
[project]
tools = []
jobs = 2
[profiles.test]
checks = ["first"]
[checks.first]
command = ["/bin/cat", "native.json"]
kind = "native"
native_operation = "read"
level = "public_read"
""")
  (room / "native.json").write("""
{"operation":"read","target":{"registry":"cargo","bucket":null},
 "checks":[{"name":"auth","status":"pass","target":"","hint":""}],
 "evidence":{"public_read":"pass"},"ready":true,"observed_at":1.5}
""")
  env ({TMPDIR: f"{room}/missing"}) {
    let report = readiness.check("test", room)?
    assert report.ready and report.results[0].evidence == "public_read passed"
  }
  assert !(room / "missing").exists()?
}
