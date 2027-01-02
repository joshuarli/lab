use server
use tokenizer
use glimmer
use prefix_cache

const chunk = 64
const filler = " The quick brown fox jumps over the lazy dog 0123456789."

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let device = argv.get(0) ?? "gpu"
  let model_dir = argv.get(1) ?? "/Users/josh/repos/lab/.work/wt/xinfer-7/.work/tmp/x6/model"
  let repeats = (argv.get(2) ?? "140").parse_int()?
  let hot_mb = (argv.get(3) ?? "4096").parse_int()?
  let root = fs.open_root(p".")?
  let cfg_text = root.read_text(p"config.json")?
  let cfg = glimmer.parse_config(cfg_text)?
  let quant = glimmer.parse_quant(cfg_text)?
  let tok = tokenizer.parse_glimmer_tokenizer(root.read_text(p"tokenizer.json")?)?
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
  let srv = server.start_server(model, tok, "native", device, cfg, quant, weights, empty_logits,
                                chunk, 1)?
  let today = server.set_today(srv, "2026-12-25")
  let dir = p"cache-store".require(RelPath)?
  match root.mkdir(dir) {
    Err(_) => (),
    Ok(_) => ()
  }
  let store_root = fs.open_root(dir)?
  let model_id = prefix_cache.identity_of(model, cfg_text, cfg_text)
  let opened = prefix_cache.open_store(store_root, model, model_id, cfg, 64, 512, 128, 512)?
  let store = prefix_cache.set_hot_budget(opened, hot_mb * 1048576)
  var session = prefix_cache.session_start(store, today)
  var content = "Read this and reply with the last word:\n"
  var r = 0
  while r < repeats {
    content += filler
    r += 1
  }
  let body = json.encode({model: model, messages: [{role: "user", content: content}],
                          max_tokens: 8, temperature: 0.0, stream: true,
                          chat_template_kwargs: {enable_thinking: true, preserve_thinking: true,
                                                 reasoning_effort: "low"}}) ?? "{}"
  var turn = 0
  var id = "c0"
  while turn < 3 {
    let t0 = time.now()
    session = prefix_cache.session_submit(session, id, body, cfg, device)?
    let t1 = time.now()
    let hs = prefix_cache.hot_stats(session.store)
    let slot0 = session.server.requests.get(id)?
    print --flush f"submit turn={turn} ms={t1 - t0} matched={session.matched} offset={slot0.gen.cache.offset} pending={slot0.gen.pending_prompt.len()} hot_blocks={hs.blocks} hot_bytes={hs.bytes} hot_hits={hs.hits} hot_misses={hs.misses} hot_stored={hs.stored} hot_promoted={hs.promoted} hot_evictions={hs.evictions}"
    var eval_ms = -1
    if turn == 2 {
      let te = time.now()
      let cache0 = session.server.requests.get(id)?.gen.cache
      for layer in cache0.layers {
        if let kk = layer.keys {
          tensor.eval(kk)?
        }
        if let vv = layer.values {
          tensor.eval(vv)?
        }
      }
      eval_ms = time.now() - te
      print --flush f"eval_cache_ms={eval_ms}"
    }
    var first_ms = -1
    var steps = 0
    while steps < 400 {
      let slot = session.server.requests.get(id)?
      if slot.closed {
        break
      }
      if slot.gen.tokens.len() > 0 and first_ms < 0 {
        first_ms = time.now() - t0
      }
      let tt = time.now()
      session = prefix_cache.session_tick(session, cfg, false, false, device)?
      let td = time.now() - tt
      if turn >= 1 or steps == 0 {
        let after = session.server.requests.get(id)?
        print --flush f"tick turn={turn} step={steps} ms={td} offset={after.gen.cache.offset} pending={after.gen.pending_prompt.len()} tokens={after.gen.tokens.len()}"
      }
      steps += 1
    }
    let t2 = time.now()
    let hs2 = prefix_cache.hot_stats(session.store)
    print --flush f"done turn={turn} first_ms={first_ms} total_ms={t2 - t0} steps={steps} hot_blocks={hs2.blocks} hot_bytes={hs2.bytes} hot_hits={hs2.hits} hot_misses={hs2.misses} hot_stored={hs2.stored} hot_promoted={hs2.promoted} hot_evictions={hs2.evictions}"
    id = f"c{turn + 1}"
    turn += 1
  }
  Ok(())
}
