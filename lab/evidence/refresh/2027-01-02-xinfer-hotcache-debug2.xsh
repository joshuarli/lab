use server
use tokenizer
use glimmer
use prefix_cache
use http_transport
use memory

const chunk = 64
const filler = " The quick brown fox jumps over the lazy dog 0123456789."

proc request_bytes(body: Str) -> Bytes {
  bytes.from_text("POST /v1/chat/completions HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\nContent-Length: " + f"{body.byte_len()}" + "\r\nConnection: close\r\n\r\n" + body)
}

proc main(...argv: List[Str]) -> Result[Unit, Error] {
  let device = argv.get(0) ?? "gpu"
  let model_dir = argv.get(1) ?? "/Users/josh/repos/lab/.work/wt/xinfer-7/.work/tmp/x6/model"
  let repeats = (argv.get(2) ?? "140").parse_int()?
  let guard_on = (argv.get(3) ?? "1").parse_int()?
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
  let store = prefix_cache.set_hot_budget(opened, 4096 * 1048576)
  var hub = http_transport.hub_cached(http_transport.hub_new(today), store)
  if guard_on > 0 {
    hub = http_transport.hub_guard(hub, memory.start(2048 * 1048576, 8)?)
  }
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
  while turn < 2 {
    let cid = f"c{turn}"
    let t0 = time.now()
    hub = http_transport.hub_feed(hub, cid, request_bytes(body))
    var first_ms = -1
    var steps = 0
    while steps < 400 {
      let ts = time.now()
      let stepped = http_transport.hub_step(hub)?
      let dt = time.now() - ts
      hub = stepped.hub
      var done = false
      var got = 0
      for emit in stepped.emits {
        got += emit.data.len()
        if emit.closed {
          done = true
        }
      }
      if turn == 1 and steps < 6 {
        print --flush f"step turn={turn} i={steps} ms={dt} emit_bytes={got} closed={done}"
      }
      if got > 0 and first_ms < 0 {
        first_ms = time.now() - t0
      }
      steps += 1
      if done {
        break
      }
    }
    let t1 = time.now()
    var hs = prefix_cache.hot_stats(store)
    if let s = hub.session {
      hs = prefix_cache.hot_stats(s.store)
    }
    print --flush f"turn={turn} first_ms={first_ms} total_ms={t1 - t0} steps={steps} hot_hits={hs.hits} hot_blocks={hs.blocks} hot_stored={hs.stored}"
    turn += 1
  }
  Ok(())
}
