##! Check capture-file fallback, contents, permissions and name reuse.

use solution

for location in json.decode(args[0])?.require(List[Str])? {
  tempdir room {
    fp"{room}/working directory".mkdir()
    fp"{room}/blocked".write("occupied")
    let target = fp"{room}/{location}"
    env ({TMPDIR: target.display()}) {
      match solution.new_capture() {
        Err(_) => print "null"
        Ok(first) => {
          let second = solution.new_capture()?
          let entries = collect {
            for path in [first, second] {
              let meta = fs.stat(path, follow_symlinks: false)?
              yield {preferred: path.parent() == target, fallback: path.parent() == p"/tmp",
                bytes: meta.size, mode: meta.mode.bit_and(0o777), kind: meta.kind}
            }
          }
          print (json.encode({distinct: first != second, entries, preserved: fp"{room}/blocked".read_text()?})?)
        }
      }
    }
  }
}
