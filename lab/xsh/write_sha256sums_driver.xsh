##! Verify file contents, publication mode and the complete final tree.

use solution

type Trial = {name: Str, files: Map[List[Int]], link: Str, folder: Str}
for item in json.decode(args[0])?.require(List[Trial])? {
  tempdir room {
    for file in item.files {
      let path = room / file.key
      path.write(bytes.from_ints(file.value)?)
    }
    if item.link != "" { (room / item.link).symlink(to: p"keep") }
    if item.folder != "" { (room / item.folder).mkdir() }
    var returned: Str? = null
    var mode: Int? = null
    if let Ok(path) = solution.write_sha256sums(room, item.name) {
      assert path == room / item.name
      assert path.is_file()?
      returned = path.relative_to(room).display()
      mode = path.metadata()?.mode.bit_and(0o777)
    }
    var entries: Map[Str] = {}
    for child in fs.walk(room, hidden: true, gitignore: false)? {
      continue when child.path == room
      let info = match child.kind {
        "file" => hash.sha256(child.path)?.hex()
        "symlink" => "link:" + child.path.readlink()?.display()
        "dir" => "dir"
        else => "unexpected"
      }
      entries = entries.set(child.path.relative_to(room).display(), info)
    }
    print (json.encode({returned, mode, entries})?)
  }
}
