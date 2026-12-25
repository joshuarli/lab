use glimmer

let dev = if args.len() > 0 { args.get(0)? } else { "cpu" }
let root = fs.open_root(p".")?

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  let text = json.encode(value)?
  print (name + " " + text)
}

let cfg = glimmer.parse_config(root.read_text(p"sealed.json")?)?
let quant = glimmer.parse_quant(root.read_text(p"sealed.quant.json")?)?
let raw = tensor.load_safetensors(root, p"sealed.safetensors", dev)?
let weights = glimmer.sanitize(raw)?
glimmer.validate(cfg, quant, weights)?
let traced = glimmer.forward_trace(cfg, quant, weights, [3, 1, 4, 1, 5], dev)?
emit("trace.sealed.cross.logits", traced.logits)?
for key in traced.trace.keys() {
  emit(f"trace.sealed.cross.{key}", traced.trace.get(key)?)?
}
let logits = glimmer.forward(cfg, quant, weights, [3, 1, 4, 1, 5], dev)?
tensor.eval(logits)?
emit("forward.sealed.cross.logits", tensor.read_f32(logits)?)?
tensor.close(logits)?
root.close()?
