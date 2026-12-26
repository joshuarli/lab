use glimmer

type Tokens = List[Int]
type Traced = {logits: List[Float], trace: Map[Str, List[Float]]}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let device = argv.get(0) ?? "gpu"
  let model_dir = argv.get(1) ?? "/Users/josh/repos/lab/.work/tmp/x6/model"
  let ids_path = argv.get(2) ?? "ids.json"
  let out_path = argv.get(3) ?? "trace.json"
  let root = fs.open_root(p".")?
  let cfg_text = root.read_text(p"config.json")?
  let cfg = glimmer.parse_config(cfg_text)?
  let quant = glimmer.parse_quant(cfg_text)?
  let ids = json.decode(root.read_text(Path(ids_path).require(RelPath)?)?)?.require(Tokens)?
  let model_root = fs.open_root(Path(model_dir))?
  var raw: Map[Str, Tensor] = map.empty()
  var shard = 1
  while shard <= 5 {
    let name = f"model-0000{shard}-of-00005.safetensors"
    let loaded = tensor.load_safetensors(model_root, fp"{name}".require(RelPath)?, device)?
    for key in loaded.keys() {
      raw = raw.set(key, glimmer.must_get(loaded, key)?)
    }
    shard += 1
  }
  let sanitized = glimmer.sanitize(raw)?
  glimmer.validate(cfg, quant, sanitized)?
  let weights = glimmer.prepare_weights(cfg, sanitized)?
  let traced = glimmer.forward_trace_last(cfg, quant, weights, ids, device, 2)?
  Path(out_path).require(RelPath)?.write(json.encode(traced.trace)?)?
  print --flush f"wrote {out_path} keys={traced.trace.len()}"
  Ok(())
}
