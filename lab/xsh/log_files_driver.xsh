##! Observe binary files and unexpanded symlinks after each submitted CLI exits.

type Trial = {data: List[Int]?, argv: List[Str]}
for trial in json.decode(args[0])?.require(List[Trial])? {
  tempdir room {
    for name in ["run dir", "out", "new", "via", "blocked/server.log"] {
      (room / name).mkdir()
    }
    if let data = trial.data { (room / "run dir/server.log").write(bytes.from_ints(data)?) }
    (room / "out/server.log").write(b"old contents")
    (room / ".keep").write(b"keep")
    (room / "alias").symlink(to: p"run dir/server.log")
    (room / "via/server.log").symlink(to: p"../out/server.log")
    let argv = trial.argv
    let out = cd (room) { run.capture --text xsh /task/solution.xsh -- @argv }?
    let entries: List[List[Str]] = collect {
      for item in fs.walk(room, hidden: true, gitignore: false)? {
        continue when item.path == room
        let name = item.path.relative_to(room).display()
        if item.path.is_symlink() {
          yield [name, "link", item.path.readlink()?.display()]
        } else {
          let data = if item.kind == "file" { item.path.read_bytes()?.hex() } else { "" }
          yield [name, item.kind, data]
        }
      }
    }
    let tree = entries |> sort-by .[0]
    print (json.encode({status: out.status.exit_code()?, stdout: out.stdout, stderr: !out.stderr.is_empty(), tree})?)
  }
}
