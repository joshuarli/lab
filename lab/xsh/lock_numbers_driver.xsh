##! Require the typed syntax error to survive the release budget reader.

use lock_text
use locks

tempdir room {
  let source = room / "budgets.json"
  for text in json.decode(args[0])?.require(List[Str])? {
    source.write(text)
    let direct = match lock_text.decode_json(source, text) {
      Err(lock_text.LockDocumentError.Invalid {path, reason, message}) => {
        assert path == source and message == f"{source}: {reason}"
        reason
      }
      else => { exit 1 }
    }
    match locks.load_budgets(source) {
      Err(locks.LockError.Invalid {path, reason, message}) => {
        assert path == source and message == f"{source}: {reason}"
        print (json.encode([direct, reason])?)
      }
      else => exit 1
    }
    assert source.read_text()? == text
  }
}
