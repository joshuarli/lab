use server
use memory
use tokenizer
use glimmer
use prefix_cache
use http_transport
use wire_json

const chunk = 64

proc open_cache(root: FsRoot, model: Str, cfg_text: Str, cfg: glimmer.Config, block: Int,
                max_blocks: Int) -> Result[prefix_cache.Store, Error] {
  let dir = Path("cache-store").require(RelPath)?
  match root.mkdir(dir) {
    Err(_) => (),
    Ok(_) => ()
  }
  let store_root = fs.open_root(dir)?
  let model_id = prefix_cache.identity_of(model, cfg_text, cfg_text)
  let initial = if max_blocks < 128 { max_blocks } else { 128 }
  prefix_cache.open_store(store_root, model, model_id, cfg, block, max_blocks, initial, max_blocks)
}

proc serve_guarded(store: prefix_cache.Store?, today: server.Server, listener: TcpListener,
                   max_chats: Int, max_steps: Int, gate: memory.State) -> Result[http_transport.ServeReport, Error] {
  if let s = store {
    return http_transport.serve_listener_guarded_cached(today, s, listener, max_chats, max_steps, gate)
  }
  http_transport.serve_listener_guarded(today, listener, max_chats, max_steps, gate)
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let device = argv.get(0) ?? "gpu"
  let model_dir = argv.get(1) ?? "/Users/josh/repos/lab/.work/tmp/x6/model"
  let port = (argv.get(2) ?? "8000").parse_int()?
  let max_chats = (argv.get(3) ?? "1").parse_int()?
  let max_steps = (argv.get(4) ?? "100000000").parse_int()?
  let guard_floor_mb = (argv.get(5) ?? "2048").parse_int()?
  let guard_sample_every = (argv.get(6) ?? "8").parse_int()?
  let cache_hot_mb = (argv.get(9) ?? "4096").parse_int()?
  # Concurrent request slots the scheduler admits at once (oMLX --max-concurrent-requests).
  let slots = (argv.get(10) ?? "1").parse_int()?
  # Block 512 trims the per-request restore build (31 blocks instead of 255 at 16K) when the
  # hot cache is on; smaller blocks stay selectable through argv 7 for finer prefix reuse.
  let default_block = if cache_hot_mb > 0 { "512" } else { "64" }
  let cache_block = (argv.get(7) ?? default_block).parse_int()?
  let cache_blocks = (argv.get(8) ?? "512").parse_int()?
  if cache_block < 0 or cache_blocks < 1 or cache_hot_mb < 0 or slots < 1 or slots > 64 {
    return Err(error.failure("cache-config"))
  }
  if cache_block > 0 and (cache_block < 2 or cache_block % chunk != 0) {
    return Err(error.failure("cache-block"))
  }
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
  let served = server.start_server(model, tok, "native", device, cfg, quant, weights, empty_logits,
                                   chunk, slots)?
  let srv = server.set_keep_logits(served, false)
  let today = server.set_today(srv, "2026-12-25")
  var store: prefix_cache.Store? = null
  if cache_block > 0 {
    let opened = open_cache(root, model, cfg_text, cfg, cache_block, cache_blocks)?
    store = prefix_cache.set_hot_budget(opened, cache_hot_mb * 1048576)
  }
  let listener = net.listen("127.0.0.1", port)?
  let port_path: Path = "port.txt"
  port_path.write(f"{listener.port}")?
  print --flush f"READY {listener.port}"
  let gate = memory.start(guard_floor_mb * 1048576, guard_sample_every)?
  let report = serve_guarded(store, today, listener, max_chats, max_steps, gate)?
  print --flush f"DONE chats={report.chats} steps={report.steps} port={report.port} guard_samples={report.guard_samples} guard_limited={report.guard_limited}"
  Ok(())
}
