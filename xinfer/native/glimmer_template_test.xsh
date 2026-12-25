##! Drive the pinned Glimmer chat-template vectors through the pure renderer.

use glimmer_template

type VectorCase = {
  name: Str,
  messages: List[glimmer_template.Message],
  options: glimmer_template.TemplateOptions,
  expected: Str? = null,
  error: Str? = null,
}

type VectorFile = {cases: List[VectorCase]}

type Row = {name: Str, ok: Bool, text: Str, error: Str}

let root = fs.open_root(p".")?
let text = root.read_text(p"glimmer_template_vectors.json")?
let decoded = json.decode(text)?
let file = decoded.require(VectorFile)?
for case in file.cases {
  let row = match glimmer_template.render_chat(case.messages, case.options) {
    Ok(rendered) => Row(name: case.name, ok: true, text: rendered, error: ""),
    Err(failure) => Row(name: case.name, ok: false, text: "", error: failure.message),
  }
  print (json.encode(row)?)
}
