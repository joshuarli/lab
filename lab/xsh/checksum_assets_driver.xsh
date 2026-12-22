##! Compare the release inventory and check the entire directory after the call.

use solution

type Entry = {name: Str, kind: Str}
type Trial = {entries: List[Entry], skip: Str}
for item in json.decode(args[0])?.require(List[Trial])? {
  tempdir room {
    for entry in item.entries {
      let path = room / entry.name
      match entry.kind {
        "dir" => path.mkdir()
        "link" => path.symlink(to: p"target")
        else => path.write("asset\n")
      }
    }
    var assets: List[Str]? = null
    if let Ok(names) = solution.checksum_assets(room, item.skip) {
      assets = names
    }
    let contents: List[Entry] = collect {
      for child in fs.walk(room, hidden: true, gitignore: false)? {
        continue when child.path == room
        let name = child.path.relative_to(room).display()
        if child.path.is_symlink() {
          assert child.path.readlink()? == p"target"
          yield Entry(name:, kind: "link")
        } else {
          if child.kind == "file" { assert child.path.read_text()? == "asset\n" }
          yield Entry(name:, kind: child.kind)
        }
      }
    }
    let entries = contents |> sort-by .name
    print (json.encode({assets: assets, entries: entries})?)
  }
}
