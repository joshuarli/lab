##! Read a synthetic transcript from a fresh directory.

use solution

for data in json.decode(args[0])?.require(List[Str])? {
  tempdir room {
    let monitor = room / "server monitor.jsonl"
    monitor.write(data)
    let value: solution.Memory = solution.memory_summary(monitor)?
    assert !monitor.is_symlink()?
    assert monitor.read_text()? == data
    assert (fs.children(room)? |> count()) == 1
    print (json.encode(value)?)
  }
}
