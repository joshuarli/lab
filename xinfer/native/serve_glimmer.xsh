use server
use memory
use tokenizer
use glimmer
use http_transport
use wire_json

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let device = argv.get(0) ?? "gpu"
  let model_dir = argv.get(1) ?? "/Users/josh/repos/lab/.work/tmp/x6/model"
  let port = (argv.get(2) ?? "8000").parse_int()?
  let max_chats = (argv.get(3) ?? "1").parse_int()?
  let max_steps = (argv.get(4) ?? "100000000").parse_int()?
  let guard_floor_mb = (argv.get(5) ?? "2048").parse_int()?
  let guard_sample_every = (argv.get(6) ?? "8").parse_int()?
  let root = fs.open_root(p".")?
  let cfg_text = root.read_text(p"config.json")?
  let cfg = glimmer.parse_config(cfg_text)?
  let quant = glimmer.parse_quant(cfg_text)?
  let tok_text = root.read_text(p"tokenizer.json")?
  let tok = tokenizer.parse_glimmer_tokenizer(tok_text)?
  let model_root = fs.open_root(Path(model_dir))?
  let model = "Muse-Glimmer-1.5-30B-oQ4e"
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
  let empty_logits: Map[Str, List[List[Float]]] = map.empty()
  let srv = server.start_server(model, tok, "native", device, cfg, quant, weights, empty_logits, 64, 1)?
  let today = server.set_today(srv, "2026-12-25")
  let listener = net.listen("127.0.0.1", port)?
  let port_path: Path = "port.txt"
  port_path.write(f"{listener.port}")?
  print --flush f"READY {listener.port}"
  let gate = memory.start(guard_floor_mb * 1048576, guard_sample_every)?
  let report = http_transport.serve_listener_guarded(today, listener, max_chats, max_steps, gate)?
  print --flush f"DONE chats={report.chats} steps={report.steps} port={report.port} guard_samples={report.guard_samples} guard_limited={report.guard_limited}"
  Ok(())
}
