use glimmer

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let root = fs.open_root(p".")?
  let cfg_text = root.read_text(p"mini-a-bf16.json")?
  let cfg = glimmer.parse_config(cfg_text)?
  let quant = glimmer.parse_quant(cfg_text)?
  let raw = tensor.load_safetensors(root, p"mini-a-bf16.safetensors", "cpu")?
  let sanitized = glimmer.sanitize(raw)?
  glimmer.validate(cfg, quant, sanitized)?
  let weights = glimmer.prepare_weights(cfg, sanitized)?
  let logits = glimmer.forward(cfg, quant, weights, [3, 1, 4, 1, 5], "cpu")?
  let last = tensor.slice(logits, 0, 4, 5)?
  let last32 = glimmer.act_f32(last)?
  tensor.eval(last32)?
  let row = tensor.read_f32(last32)?
  print --flush (json.encode({dtype: cfg.dtype, logits: row})?)
  Ok(())
}
