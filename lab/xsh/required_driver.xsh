##! Check workflow path lists without running any workflows.

use solution

for text in json.decode(args[0])?.require(List[Str])? {
  match solution.parse_required(text) {
    Ok(paths) => print (json.encode(paths)?)
    Err(problem) => print (json.encode(problem.message)?)
  }
}
