##! Observe the public error type, path, reason and user-facing diagnostic.

use solution

type Trial = {source: Str, text: Str}
for trial in json.decode(args[0])?.require(List[Trial])? {
  let file = fp"{trial.source}"
  match solution.decode_json(file, trial.text) {
    Ok(value) => print (json.encode({value})?)
    Err(solution.LockDocumentError.Invalid {path, reason, message}) => {
      if path != file or message != f"{file}: {reason}" {
        print "null"
        continue
      }
      match json.decode(trial.text) {
        Err(CodecError.Syntax {..}) => print (json.encode({syntax: reason})?)
        Err(problem) => print (json.encode({wrapped: reason == f"invalid JSON: {problem.message}"})?)
        Ok(_) => print "null"
      }
    }
    Err(_) => print "null"
  }
}
