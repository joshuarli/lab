use glimmer
use generation

type ChunkCase = {tokens: Int, ids: List[Int]}
type ChunkInput = {probes: List[Int], decode: Int, cases: Map[Str, ChunkCase]}
type ProbeRow = {tokens: Int, probes: List[Float]}
type ProbeOutput = {cases: Map[Str, ProbeRow]}

proc chunked_last_logits(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                         tokens: List[Int], chunk: Int, device: Str) -> Result[List[Float], Error] {
  var cache = generation.cache_empty(cfg)
  var pos = 0
  var logits: List[Float] = []
  while pos < tokens.len() {
    var size = tokens.len() - pos
    if size > chunk {
      size = chunk
    }
    let out = generation.forward_cached(cfg, quant, weights, tokens[pos..pos + size], cache, device)?
    generation.cache_retire(cache, out.cache)?
    cache = out.cache
    logits = out.logits
    pos += size
  }
  Ok(logits)
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let device = argv.get(0) ?? "gpu"
  let model_dir = argv.get(1) ?? "/Users/josh/repos/lab/.work/tmp/x6/model"
  let input_path = argv.get(2) ?? "chunk-input.json"
  let out_path = argv.get(3) ?? "chunk-xsh.json"
  let root = fs.open_root(p".")?
  let cfg_text = root.read_text(p"config.json")?
  let cfg = glimmer.parse_config(cfg_text)?
  let quant = glimmer.parse_quant(cfg_text)?
  let input = json.decode(root.read_text(Path(input_path).require(RelPath)?)?)?.require(ChunkInput)?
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
  var rows: Map[Str, ProbeRow] = map.empty()
  for name in input.cases.keys() {
    let entry = input.cases.get(name)?
    let logits = chunked_last_logits(cfg, quant, weights, entry.ids, 32, device)?
    var values: List[Float] = []
    for id in input.probes {
      values += [logits.get(id)?]
    }
    rows = rows.set(name, ProbeRow(tokens: entry.ids.len(), probes: values))
  }
  Path(out_path).require(RelPath)?.write(json.encode(ProbeOutput(cases: rows))?)?
  print --flush f"wrote {out_path} cases={rows.len()}"
  Ok(())
}
