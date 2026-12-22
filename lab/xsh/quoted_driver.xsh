##! Exercise Python-style quoting directly and through target and lock diagnostics.

use targets
use lock_text

for value in json.decode(args[0])?.require(List[Str])? {
  match targets.target_for_triple(value) {
    Err(targets.TargetError.Unsupported {message}) => {
      print (json.encode([targets.quoted(value), lock_text.listed([value, "plain"]), message])?)
    }
    else => exit 1
  }
}
