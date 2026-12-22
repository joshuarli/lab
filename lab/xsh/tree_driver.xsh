##! Compare the complete tree left by each overlay command.

for payload in json.decode(args[0])?.require(List[Str])? {
  tempdir room {
    let tree = fp"{room}/target tree"
    tree.mkdir()
    fp"{tree}/old".write("before")
    fp"{tree}/.keep".write("unrelated")
    let out = cd (room) { run.capture --text xsh /task/solution.xsh -- "target tree" $payload }?
    var entries: List[List[Str]] = []
    for item in fs.walk(room, hidden: true, gitignore: false)? {
      if item.path == room { continue }
      let name = item.path.relative_to(room).display()
      let contents = if item.kind == "file" { item.path.read_text()? } else { "" }
      entries += [[name, item.kind, contents]]
    }
    let ordered = entries |> sort-by .[0]
    print (json.encode({status: out.status.exit_code()?, stdout: out.stdout, stderr: !out.stderr.is_empty(), tree: ordered})?)
  }
}
