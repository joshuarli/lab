##! Observe complete directory contents including unexpanded symlink targets.

for argv in json.decode(args[0])?.require(List[List[Str]])? {
  tempdir room {
    fp"{room}/.keep".write("untouched\n")
    fp"{room}/old".write("before")
    fp"{room}/empty".mkdir()
    fp"{room}/build one".mkdir()
    fp"{room}/build one/info".write("version\n")
    fp"{room}/alias".symlink(to: p"build one")
    fp"{room}/live".symlink(to: p"old")
    let out = cd (room) { run.capture --text xsh /task/solution.xsh -- @argv }?
    let entries: List[List[Str]] = collect {
      for item in fs.walk(room, hidden: true, gitignore: false)? {
        continue when item.path == room
        let name = item.path.relative_to(room).display()
        if item.path.is_symlink() {
          let target = item.path.readlink()?
          if target.display().starts_with(f"{room}/") {
            yield [name, "absolute", target.relative_to(room).display()]
          } else {
            yield [name, "link", target.display()]
          }
        } else {
          let contents = if item.kind == "file" { item.path.read_text()? } else { "" }
          yield [name, item.kind, contents]
        }
      }
    }
    let ordered = entries |> sort-by .[0]
    print (json.encode({status: out.status.exit_code()?, stdout: out.stdout, stderr: !out.stderr.is_empty(), tree: ordered})?)
  }
}
