##! Compare complete renderer and release manifest bytes, including whitespace.

use python_json
use release_assets

type Trial = {values: List[Str], manifests: List[Str]}
let trial = json.decode(args[0])?.require(Trial)?
for text in trial.values {
  print (json.encode(python_json.render(json.decode(text)?)?)?)
}
for text in trial.manifests {
  let fields = json.decode(text)?.require(Map[Any])?
  print (json.encode(release_assets.manifest_text(fields)?)?)
}
