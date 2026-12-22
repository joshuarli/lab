##! Check typed targets, the original path and preservation of the input.

use solution

for text in json.decode(args[0])?.require(List[Str])? {
  tempdir room {
    let file = room / "release budgets.json"
    file.write(text)
    match solution.load_budgets(file) {
      Ok(value) => {
        assert value.path == file
        print (json.encode(value.targets)?)
      }
      Err(_) => print "null"
    }
    assert file.is_file()?
    assert file.read_text()? == text
    assert (fs.children(room)? |> count()) == 1
  }
}
