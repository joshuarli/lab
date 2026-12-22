##! Check success and exact errors without selecting the machine running the test.

use solution

for pair in json.decode(args[0])?.require(List[List[Str]])? {
  match solution.native_target(pair[0], pair[1]) {
    Ok(triple) => print (json.encode({ok: true, result: triple})?)
    Err(e) => print (json.encode({ok: false, result: e.message})?)
  }
}
