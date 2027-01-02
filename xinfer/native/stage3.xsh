use glimmer
use tokenizer
use generation

let dev = if args.len() > 0 { args.get(0)? } else { "cpu" }
let root = fs.open_root(p".")?

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  let text = json.encode(value)?
  print (name + " " + text)
}

proc emit_logits(name: Str, values: List[Float]) -> Result[Unit, Error] {
  emit(name, values)
}

proc cache_position_major(cfg: glimmer.Config, li: Int, cache_tensor: Tensor, positions: Int, offset: Int) -> Result[Tensor, Error] {
  # Full-attention caches are preallocated head-first buffers [kv_heads, capacity, dim]; the
  # oracle reads the filled prefix position-major [positions, kv_heads, dim] like the
  # sliding-layer caches. Sliding caches are head-first rings [kv_heads, window, dim] whose slot
  # for absolute position p is p % window; the oracle reads the temporal window position-major.
  if cfg.layer_types.get(li)? == "full_attention" {
    let filled = tensor.slice(cache_tensor, 1, 0, positions)?
    tensor.transpose(filled, [1, 0, 2])
  } else {
    let window = cfg.sliding_window
    var temporal = cache_tensor
    if offset <= window {
      temporal = tensor.slice(cache_tensor, 1, 0, offset)?
    } else {
      let start = offset % window
      if start != 0 {
        temporal = tensor.concatenate([tensor.slice(cache_tensor, 1, start, window)?,
                                       tensor.slice(cache_tensor, 1, 0, start)?], 1)?
      }
    }
    tensor.transpose(temporal, [1, 0, 2])
  }
}

proc emit_cache(cfg: glimmer.Config, prefix: Str, cache: generation.Cache) -> Result[Unit, Error] {
  var li = 0
  for layer in cache.layers {
    if let keys = layer.keys {
      let k_t = cache_position_major(cfg, li, keys, layer.length, cache.offset)?
      tensor.eval(k_t)?
      emit(f"{prefix}.{li}.keys", tensor.read_f32(k_t)?)?
    } else {
      emit(f"{prefix}.{li}.keys", [])?
    }
    if let values = layer.values {
      let v_t = cache_position_major(cfg, li, values, layer.length, cache.offset)?
      tensor.eval(v_t)?
      emit(f"{prefix}.{li}.values", tensor.read_f32(v_t)?)?
    } else {
      emit(f"{prefix}.{li}.values", [])?
    }
    li += 1
  }
  Ok(())
}

proc layer_lengths(cache: generation.Cache) -> List[Int] {
  var out: List[Int] = []
  for layer in cache.layers {
    out += [layer.length]
  }
  out
}

proc gens_bad(tok: tokenizer.Tokenizer, cfg: glimmer.Config, quant: glimmer.Quant,
              weights: Map[Str, Tensor], prompt: List[Int], max_tokens: Int, chunk: Int,
              cancel_after: Int, cancel_chunk: Int, device: Str) -> Result[Str, Error] {
  let options = generation.GenOptions(max_tokens: max_tokens,
    sampler: generation.Sampler(temperature: 0.0, top_k: 0, top_p: 1.0), seed: 1,
    stop_tokens: [], stop_strings: [], stop_reasoning: false, chunk: chunk,
    cancel_after: cancel_after, cancel_chunk: cancel_chunk, teacher: [])
  match generation.generate(tok, cfg, quant, weights, prompt, options, device) {
    Err(e) => Ok(e.message),
    Ok(_) => Ok("UNEXPECTED")
  }
}

type TemplateCase = {
  name: Str,
  messages: List[generation.Message],
  options: generation.TemplateOptions,
}

type ThinkingCase = {name: Str, chunks: List[Str]}

type EncodeCases = {gen: List[Str], full: List[Str]}

type TokCases = {
  encode: EncodeCases,
  detok: List[List[Int]],
  bad: Map[Str, Str],
  bad_chars: Map[Str, Str],
  bad_ids: List[Int],
}

type SamplingCase = {
  name: Str,
  temperature: Float,
  top_k: Int,
  top_p: Float,
  seed: Int,
  draws: Int,
}

type SamplingFile = {logits: List[Float], cases: List[SamplingCase]}

type GrammarFile = {prefixes: List[Str], prompt: List[Int], max_steps: Int, eos: Int}

type GrammarRun = {prompt: List[Int], max_steps: Int, eos: Int}

type StopCase = {
  name: Str,
  prompt: List[Int],
  max_tokens: Int,
  seed: Int,
  teacher: List[Int],
  stop_tokens: List[Int],
  stop_strings: List[Str],
  stop_reasoning: Bool,
}

type GreedyRun = {prompt: List[Int], max_tokens: Int, seed: Int}
type PrefillRun = {seq: List[Int], chunk: Int}
type DecodeRun = {seq: List[Int], prefix: Int}
type SeqRun = {seq: List[Int]}
type CancelPrefillRun = {prompt: List[Int], chunk: Int, cancel_chunk: Int, max_tokens: Int}
type CancelDecodeRun = {prompt: List[Int], max_tokens: Int, cancel_after: Int}
type CachedRun = {seq: List[Int], prefix: Int}
type BatchRun = {lane_a: List[Int], lane_b: List[Int], steps: Int}

type GenFixtures = {
  greedy: GreedyRun,
  prefill: PrefillRun,
  decode: DecodeRun,
  offsets: SeqRun,
  wraparound: SeqRun,
  cancel_prefill: CancelPrefillRun,
  cancel_decode: CancelDecodeRun,
  cached: CachedRun,
  batch: BatchRun,
  grammar: GrammarRun,
}

let cfg = glimmer.parse_config(root.read_text(p"mini-a.json")?)?
let quant = glimmer.parse_quant(root.read_text(p"mini-a.quant.json")?)?
let raw = tensor.load_safetensors(root, p"mini-a.safetensors", dev)?
let weights = glimmer.sanitize(raw)?
match glimmer.validate(cfg, quant, weights) {
  Err(e) => {
    print ("model error " + e.message)
    exit 1
  },
  Ok(_) => ()
}
let tok_gen = tokenizer.parse_tokenizer(root.read_text(p"tok-gen.json")?)?
let fixtures_any = json.decode(root.read_text(p"generation.json")?)?
let fixtures = fixtures_any.require(GenFixtures)?

if dev == "cpu" {
  ## Tokenizer identity.
  let tok_full = tokenizer.parse_tokenizer(root.read_text(p"tok-full.json")?)?
  let cases_any = json.decode(root.read_text(p"tokenizer_cases.json")?)?
  let cases = cases_any.require(TokCases)?
  emit("tokenizer.gen.vocab_size", tokenizer.vocab_size(tok_gen))?
  emit("tokenizer.full.vocab_size", tokenizer.vocab_size(tok_full))?
  for i in range(cases.encode.gen.len()) {
    let text = cases.encode.gen.get(i)?
    let ids = tokenizer.encode(tok_gen, text)?
    emit(f"tokenizer.gen.encode.{i}", ids)?
    emit(f"tokenizer.gen.decode.{i}", tokenizer.decode(tok_gen, ids)?)?
  }
  for i in range(cases.encode.full.len()) {
    let text = cases.encode.full.get(i)?
    let ids = tokenizer.encode(tok_full, text)?
    emit(f"tokenizer.full.encode.{i}", ids)?
    emit(f"tokenizer.full.decode.{i}", tokenizer.decode(tok_full, ids)?)?
  }
  for i in range(cases.detok.len()) {
    let ids = cases.detok.get(i)?
    var detok = tokenizer.Detok(first: true)
    var deltas: List[Str] = []
    for id in ids {
      let step = tokenizer.detok_add(tok_gen, detok, id)?
      detok = step.detok
      deltas += [step.text]
    }
    emit(f"tokenizer.gen.detok.{i}", deltas)?
  }
  for key in cases.bad.keys() {
    let name = cases.bad.get(key)?
    let text = root.read_text(fp"{name}".require(RelPath)?)?
    let message = match tokenizer.parse_tokenizer(text) {
      Err(e) => e.message,
      Ok(_) => "UNEXPECTED"
    }
    emit("tokenizer.error." + key, message)?
  }
  let bad_gen = match tokenizer.encode(tok_gen, cases.bad_chars.get("gen")?) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("tokenizer.error.encode-gen", bad_gen)?
  let bad_full = match tokenizer.encode(tok_full, cases.bad_chars.get("full")?) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("tokenizer.error.encode-full", bad_full)?
  let bad_id = cases.bad_ids.get(0)?
  let decode_error = match tokenizer.decode(tok_gen, [bad_id]) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("tokenizer.error.decode-gen", decode_error)?
  let segment_error = match tokenizer.segment(tok_gen, cases.bad_ids.get(1)?) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("tokenizer.error.segment-gen", segment_error)?

  ## Template identity.
  let templates_any = json.decode(root.read_text(p"template.json")?)?
  let templates = templates_any.require(List[TemplateCase])?
  for index in range(templates.len()) {
    let case = templates.get(index)?
    match generation.render_chat(case.messages, case.options) {
      Ok(text) => emit("template." + case.name + ".text", text)?,
      Err(e) => emit("template." + case.name + ".error", e.message)?
    }
  }

  ## Channel splitter identity.
  let thinking_any = json.decode(root.read_text(p"thinking.json")?)?
  let thinking = thinking_any.require(List[ThinkingCase])?
  for index in range(thinking.len()) {
    let case = thinking.get(index)?
    var state = generation.channel_new()
    for i in range(case.chunks.len()) {
      let delta = generation.channel_feed(state, case.chunks.get(i)?)?
      state = delta.state
      emit(f"thinking.{case.name}.feed.{i}.stream", delta.stream)?
      emit(f"thinking.{case.name}.feed.{i}.visible", delta.visible)?
    }
    let done = generation.channel_finish(state)?
    emit(f"thinking.{case.name}.finish.stream", done.stream)?
    emit(f"thinking.{case.name}.finish.visible", done.visible)?
    emit(f"thinking.{case.name}.stopped", state.stopped)?
  }

  ## Greedy identity.
  let greedy_options = generation.GenOptions(max_tokens: fixtures.greedy.max_tokens,
    sampler: generation.Sampler(temperature: 0.0, top_k: 0, top_p: 1.0),
    seed: fixtures.greedy.seed, stop_tokens: [46, 47], stop_strings: [],
    stop_reasoning: false, chunk: 0, cancel_after: -1, cancel_chunk: -1, teacher: [])
  let greedy = generation.generate(tok_gen, cfg, quant, weights, fixtures.greedy.prompt, greedy_options, dev)?
  emit("greedy.tokens", greedy.tokens)?
  emit("greedy.text", greedy.text)?
  emit("greedy.reason", greedy.reason)?

  ## Sampling identity.
  let sampling_any = json.decode(root.read_text(p"sampling.json")?)?
  let sampling = sampling_any.require(SamplingFile)?
  for index in range(sampling.cases.len()) {
    let case = sampling.cases.get(index)?
    var rng = generation.rng_new(case.seed)?
    var tokens: List[Int] = []
    let sampler = generation.Sampler(temperature: case.temperature, top_k: case.top_k, top_p: case.top_p)
    for j in range(case.draws) {
      let picked = generation.sample(sampling.logits, sampler, rng)?
      rng = picked.rng
      tokens += [picked.token]
    }
    emit("sampling." + case.name + ".tokens", tokens)?
    emit("sampling." + case.name + ".rng", rng.state)?
  }
  let unit_sampler = generation.Sampler(temperature: 1.0, top_k: 0, top_p: 1.0)
  let rng_one = generation.Rng(state: 1)
  let err_temperature = match generation.sample(sampling.logits,
      generation.Sampler(temperature: -0.5, top_k: 0, top_p: 1.0), rng_one) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("sampling.error.temperature", err_temperature)?
  let err_top_k = match generation.sample(sampling.logits,
      generation.Sampler(temperature: 1.0, top_k: -1, top_p: 1.0), rng_one) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("sampling.error.top-k", err_top_k)?
  let err_top_p_zero = match generation.sample(sampling.logits,
      generation.Sampler(temperature: 1.0, top_k: 0, top_p: 0.0), rng_one) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("sampling.error.top-p-zero", err_top_p_zero)?
  let err_top_p_high = match generation.sample(sampling.logits,
      generation.Sampler(temperature: 1.0, top_k: 0, top_p: 1.5), rng_one) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("sampling.error.top-p-high", err_top_p_high)?
  let err_seed = match generation.rng_new(0) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("sampling.error.seed", err_seed)?
  let err_logits = match generation.sample([], unit_sampler, rng_one) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("sampling.error.logits", err_logits)?

  ## Stops identity.
  let stops_any = json.decode(root.read_text(p"stops.json")?)?
  let stops = stops_any.require(List[StopCase])?
  for index in range(stops.len()) {
    let case = stops.get(index)?
    let options = generation.GenOptions(max_tokens: case.max_tokens,
      sampler: generation.Sampler(temperature: 0.0, top_k: 0, top_p: 1.0), seed: case.seed,
      stop_tokens: case.stop_tokens, stop_strings: case.stop_strings,
      stop_reasoning: case.stop_reasoning, chunk: 0, cancel_after: -1, cancel_chunk: -1,
      teacher: case.teacher)
    let outcome = generation.generate(tok_gen, cfg, quant, weights, case.prompt, options, dev)?
    emit(f"stops.{case.name}.tokens", outcome.tokens)?
    emit(f"stops.{case.name}.text", outcome.text)?
    emit(f"stops.{case.name}.reason", outcome.reason)?
  }
  let bad_max = gens_bad(tok_gen, cfg, quant, weights, fixtures.greedy.prompt, -1, 0, -1, -1, dev)?
  emit("stops.error.max-tokens", bad_max)?
  let bad_chunk = gens_bad(tok_gen, cfg, quant, weights, fixtures.greedy.prompt, 1, -1, -1, -1, dev)?
  emit("stops.error.chunk", bad_chunk)?
  let bad_cancel = gens_bad(tok_gen, cfg, quant, weights, fixtures.greedy.prompt, 1, 0, -2, -1, dev)?
  emit("stops.error.cancel", bad_cancel)?
  let bad_prompt = gens_bad(tok_gen, cfg, quant, weights, [], 1, 0, -1, -1, dev)?
  emit("stops.error.prompt", bad_prompt)?

  ## Grammar identity.
  let grammar_any = json.decode(root.read_text(p"grammar.json")?)?
  let grammar = grammar_any.require(GrammarFile)?
  for i in range(grammar.prefixes.len()) {
    let state = generation.grammar_step(generation.grammar_start(), grammar.prefixes.get(i)?)
    emit(f"grammar.mask.{i}", generation.grammar_allowed(tok_gen, state, grammar.eos))?
  }
  let constrained = generation.constrained_greedy(tok_gen, cfg, quant, weights, grammar.prompt,
    grammar.max_steps, grammar.eos, dev)?
  emit("grammar.run.tokens", constrained.tokens)?
  emit("grammar.run.text", constrained.text)?
  emit("grammar.run.reason", constrained.reason)?
  let steps_error = match generation.constrained_greedy(tok_gen, cfg, quant, weights, grammar.prompt, 1, grammar.eos, dev) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("grammar.error.steps", steps_error)?

  ## Prefill identity.
  let seq = fixtures.prefill.seq
  let empty = generation.cache_empty(cfg)
  let one = generation.forward_cached(cfg, quant, weights, seq, empty, dev)?
  emit("prefill.one.logits", one.logits)?
  emit_cache(cfg, "prefill.one.cache", one.cache)?
  let graph_logits = glimmer.forward(cfg, quant, weights, seq, dev)?
  tensor.eval(graph_logits)?
  let graph_all = tensor.read_f32(graph_logits)?
  emit("prefill.graph.logits", graph_all[graph_all.len() - cfg.vocab_size..graph_all.len()])?
  tensor.close(graph_logits)?
  var cache = generation.cache_empty(cfg)
  var position = 0
  var last_logits: List[Float] = []
  while position < seq.len() {
    var size = seq.len() - position
    if fixtures.prefill.chunk < size {
      size = fixtures.prefill.chunk
    }
    let out = generation.forward_cached(cfg, quant, weights, seq[position..position + size], cache, dev)?
    cache = out.cache
    last_logits = out.logits
    position += size
  }
  emit("prefill.chunked.logits", last_logits)?
  emit("prefill.chunked.offset", cache.offset)?
  emit_cache(cfg, "prefill.chunked.cache", cache)?

  ## Chunking identity.
  let chunk_sizes = [2, 2, 1, 1, 1]
  var chunk_cache = generation.cache_empty(cfg)
  var chunk_pos = 0
  for i in range(chunk_sizes.len()) {
    let size = chunk_sizes.get(i)?
    let out = generation.forward_cached(cfg, quant, weights, seq[chunk_pos..chunk_pos + size], chunk_cache, dev)?
    chunk_cache = out.cache
    chunk_pos += size
    emit(f"chunking.step.{i}.offset", chunk_cache.offset)?
    emit(f"chunking.step.{i}.lengths", layer_lengths(chunk_cache))?
    emit_cache(cfg, f"chunking.step.{i}.cache", chunk_cache)?
  }

  ## Mixed continuous-batching identity: a chunk lane and a decode lane in one forward must
  ## equal the serial forwards lane by lane.
  let mixed_seq = fixtures.cached.seq
  let mixed_a0 = generation.forward_cached(cfg, quant, weights, mixed_seq[0..3], generation.cache_empty(cfg), dev)?
  let mixed_b0 = generation.forward_cached(cfg, quant, weights, mixed_seq[0..3], generation.cache_empty(cfg), dev)?
  let mixed_rows_a = mixed_seq[3..6]
  let mixed_rows_b = [mixed_seq.get(3)?]
  let mixed_out = generation.forward_lanes(cfg, quant, weights, [mixed_a0.cache, mixed_b0.cache],
                                           [mixed_rows_a, mixed_rows_b], dev, true)?
  let mixed_a = mixed_out.get(0)?
  let mixed_b = mixed_out.get(1)?
  emit_logits("mixed.lane.0.logits", mixed_a.logits)?
  emit_logits("mixed.lane.1.logits", mixed_b.logits)?
  emit("mixed.lane.0.argmax", mixed_a.argmax)?
  emit("mixed.lane.1.argmax", mixed_b.argmax)?
  emit("mixed.lane.0.offset", mixed_a.cache.offset)?
  emit("mixed.lane.1.offset", mixed_b.cache.offset)?
  emit_cache(cfg, "mixed.lane.0.cache", mixed_a.cache)?
  emit_cache(cfg, "mixed.lane.1.cache", mixed_b.cache)?
  let mixed_sa = generation.forward_cached(cfg, quant, weights, mixed_rows_a, mixed_a0.cache, dev)?
  let mixed_sb = generation.forward_cached(cfg, quant, weights, mixed_rows_b, mixed_b0.cache, dev)?
  emit_logits("mixed.serial.0.logits", mixed_sa.logits)?
  emit_logits("mixed.serial.1.logits", mixed_sb.logits)?
  emit("mixed.serial.0.argmax", mixed_sa.argmax)?
  emit("mixed.serial.1.argmax", mixed_sb.argmax)?
  let mixed_g = generation.forward_lanes(cfg, quant, weights, [mixed_a0.cache, mixed_b0.cache],
                                         [mixed_rows_a, mixed_rows_b], dev, false)?
  emit("mixed.greedy.0.argmax", mixed_g.get(0)?.argmax)?
  emit("mixed.greedy.1.argmax", mixed_g.get(1)?.argmax)?
  emit("mixed.greedy.0.logits_len", mixed_g.get(0)?.logits.len())?
  emit("mixed.greedy.1.logits_len", mixed_g.get(1)?.logits.len())?

  ## Decode identity.
  let decode_seq = fixtures.decode.seq
  let prefix = fixtures.decode.prefix
  var decode_cache = generation.cache_empty(cfg)
  let head = generation.forward_cached(cfg, quant, weights, decode_seq[0..prefix], decode_cache, dev)?
  decode_cache = head.cache
  for position2 in range(prefix, decode_seq.len()) {
    let token = decode_seq.get(position2)?
    let out = generation.forward_cached(cfg, quant, weights, [token], decode_cache, dev)?
    decode_cache = out.cache
    emit_logits(f"decode.logits.{position2}", out.logits)?
  }
  emit("decode.lengths", layer_lengths(decode_cache))?
  emit("decode.offset", decode_cache.offset)?
  let error_token_empty = match generation.forward_cached(cfg, quant, weights, [], generation.cache_empty(cfg), dev) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("decode.error.token-empty", error_token_empty)?
  let bad_layers = generation.Cache(layers: [], offset: 0)
  let error_cache_layers = match generation.forward_cached(cfg, quant, weights, [3], bad_layers, dev) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("decode.error.cache-layers", error_cache_layers)?
  let short_layers = generation.Cache(layers: [
    generation.LayerCache(keys: null, values: null, length: 0),
    generation.LayerCache(keys: null, values: null, length: 0),
    generation.LayerCache(keys: null, values: null, length: 0),
    generation.LayerCache(keys: null, values: null, length: 0)
  ], offset: 1)
  let error_cache_shape_length = match generation.forward_cached(cfg, quant, weights, [3], short_layers, dev) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("decode.error.cache-shape-length", error_cache_shape_length)?
  let one_tensor = tensor.from_f32([1], [1.0], dev)?
  let bad_keys_layers = generation.Cache(layers: [
    generation.LayerCache(keys: null, values: null, length: 0),
    generation.LayerCache(keys: one_tensor, values: null, length: 0),
    generation.LayerCache(keys: null, values: null, length: 0),
    generation.LayerCache(keys: null, values: null, length: 0)
  ], offset: 0)
  let error_cache_shape_keys = match generation.forward_cached(cfg, quant, weights, [3], bad_keys_layers, dev) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("decode.error.cache-shape-keys", error_cache_shape_keys)?
  let ring_ok = tensor.zeros([2, 3, 16], "f32", dev)?
  let full_ok = tensor.zeros([2, 1, 16], "f32", dev)?
  let ring_bad = tensor.zeros([3, 2, 16], "f32", dev)?
  let bad_ring_layers = generation.Cache(layers: [
    generation.LayerCache(keys: ring_ok, values: ring_ok, length: 1),
    generation.LayerCache(keys: ring_bad, values: ring_bad, length: 1),
    generation.LayerCache(keys: full_ok, values: full_ok, length: 1),
    generation.LayerCache(keys: ring_ok, values: ring_ok, length: 1)
  ], offset: 1)
  let error_cache_shape_ring = match generation.forward_cached(cfg, quant, weights, [3], bad_ring_layers, dev) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("decode.error.cache-shape-ring", error_cache_shape_ring)?
  let long_prompt = [0 for i in range(cfg.max_position_embeddings + 1)]
  let long_options = generation.GenOptions(max_tokens: 1,
    sampler: generation.Sampler(temperature: 0.0, top_k: 0, top_p: 1.0), seed: 1,
    stop_tokens: [], stop_strings: [], stop_reasoning: false, chunk: 0,
    cancel_after: -1, cancel_chunk: -1, teacher: [])
  let error_context = match generation.generate(tok_gen, cfg, quant, weights, long_prompt, long_options, dev) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("decode.error.context-length", error_context)?
  let error_token_range = match generation.forward_cached(cfg, quant, weights, [cfg.vocab_size], generation.cache_empty(cfg), dev) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("decode.error.token-range", error_token_range)?
  let error_batch = match generation.decode_batch(cfg, quant, weights,
      [generation.Lane(cache: generation.cache_empty(cfg), logits: [])], [3, 4], dev) {
    Err(e) => e.message,
    Ok(_) => "UNEXPECTED"
  }
  emit("decode.error.batch-length", error_batch)?

  ## Offsets identity (single-token decode from an empty cache).
  let offset_seq = fixtures.offsets.seq
  var offset_cache = generation.cache_empty(cfg)
  for i in range(offset_seq.len()) {
    let out = generation.forward_cached(cfg, quant, weights, [offset_seq.get(i)?], offset_cache, dev)?
    offset_cache = out.cache
    emit(f"offsets.step.{i}.offset", offset_cache.offset)?
    emit(f"offsets.step.{i}.lengths", layer_lengths(offset_cache))?
    emit_logits(f"offsets.step.{i}.logits", out.logits)?
  }

  ## Wraparound identity.
  let wrap_seq = fixtures.wraparound.seq
  var wrap_cache = generation.cache_empty(cfg)
  let wrap_a = generation.forward_cached(cfg, quant, weights, wrap_seq[0..4], wrap_cache, dev)?
  let wrap_b = generation.forward_cached(cfg, quant, weights, wrap_seq[4..wrap_seq.len()], wrap_a.cache, dev)?
  wrap_cache = wrap_b.cache
  emit("wraparound.lengths", layer_lengths(wrap_cache))?
  emit("wraparound.logits", wrap_b.logits)?
  for li in range(wrap_cache.layers.len()) {
    let layer = wrap_cache.layers.get(li)?
    if let keys = layer.keys {
      let k_t = cache_position_major(cfg, li, keys, layer.length, wrap_cache.offset)?
      tensor.eval(k_t)?
      emit(f"wraparound.layer.{li}.keys", tensor.read_f32(k_t)?)?
    } else {
      emit(f"wraparound.layer.{li}.keys", [])?
    }
    if let values = layer.values {
      let v_t = cache_position_major(cfg, li, values, layer.length, wrap_cache.offset)?
      tensor.eval(v_t)?
      emit(f"wraparound.layer.{li}.values", tensor.read_f32(v_t)?)?
    } else {
      emit(f"wraparound.layer.{li}.values", [])?
    }
  }

  ## Cancel-restart identity.
  let cp = fixtures.cancel_prefill
  let greedy_sampler = generation.Sampler(temperature: 0.0, top_k: 0, top_p: 1.0)
  let cp_cancel = generation.GenOptions(max_tokens: cp.max_tokens, sampler: greedy_sampler, seed: 1,
    stop_tokens: [46, 47], stop_strings: [], stop_reasoning: false, chunk: cp.chunk,
    cancel_after: -1, cancel_chunk: cp.cancel_chunk, teacher: [])
  let cp_part = generation.generate(tok_gen, cfg, quant, weights, cp.prompt, cp_cancel, dev)?
  emit("cancel.prefill.tokens", cp_part.tokens)?
  emit("cancel.prefill.text", cp_part.text)?
  emit("cancel.prefill.reason", cp_part.reason)?
  emit("cancel.prefill.offset", cp_part.cache.offset)?
  emit("cancel.prefill.logits", cp_part.logits)?
  let cp_fresh = generation.forward_cached(cfg, quant, weights, cp.prompt[0..2], generation.cache_empty(cfg), dev)?
  emit("cancel.prefill.fresh.logits", cp_fresh.logits)?
  let cp_resume_opts = generation.GenOptions(max_tokens: cp.max_tokens, sampler: greedy_sampler, seed: 1,
    stop_tokens: [46, 47], stop_strings: [], stop_reasoning: false, chunk: cp.chunk,
    cancel_after: -1, cancel_chunk: -1, teacher: [])
  let cp_resumed = generation.resume(tok_gen, cfg, quant, weights, cp_part, cp_resume_opts, dev)?
  emit("cancel.prefill.resumed.tokens", cp_resumed.tokens)?
  emit("cancel.prefill.resumed.text", cp_resumed.text)?
  emit("cancel.prefill.resumed.reason", cp_resumed.reason)?
  emit("cancel.prefill.resumed.logits", cp_resumed.logits)?
  let cp_full = generation.generate(tok_gen, cfg, quant, weights, cp.prompt, cp_resume_opts, dev)?
  emit("cancel.prefill.full.tokens", cp_full.tokens)?
  emit("cancel.prefill.full.text", cp_full.text)?
  emit("cancel.prefill.full.reason", cp_full.reason)?
  emit("cancel.prefill.full.logits", cp_full.logits)?

  let cd = fixtures.cancel_decode
  let cd_cancel = generation.GenOptions(max_tokens: cd.max_tokens, sampler: greedy_sampler, seed: 1,
    stop_tokens: [46, 47], stop_strings: [], stop_reasoning: false, chunk: 0,
    cancel_after: cd.cancel_after, cancel_chunk: -1, teacher: [])
  let cd_part = generation.generate(tok_gen, cfg, quant, weights, cd.prompt, cd_cancel, dev)?
  emit("cancel.decode.tokens", cd_part.tokens)?
  emit("cancel.decode.text", cd_part.text)?
  emit("cancel.decode.reason", cd_part.reason)?
  emit("cancel.decode.offset", cd_part.cache.offset)?
  emit("cancel.decode.logits", cd_part.logits)?
  let cd_prefix = cd.prompt + cd_part.tokens
  let cd_fresh = generation.forward_cached(cfg, quant, weights, cd_prefix, generation.cache_empty(cfg), dev)?
  emit("cancel.decode.fresh.logits", cd_fresh.logits)?
  let cd_resume_opts = generation.GenOptions(max_tokens: cd.max_tokens, sampler: greedy_sampler, seed: 1,
    stop_tokens: [46, 47], stop_strings: [], stop_reasoning: false, chunk: 0,
    cancel_after: -1, cancel_chunk: -1, teacher: [])
  let cd_resumed = generation.resume(tok_gen, cfg, quant, weights, cd_part, cd_resume_opts, dev)?
  emit("cancel.decode.resumed.tokens", cd_resumed.tokens)?
  emit("cancel.decode.resumed.text", cd_resumed.text)?
  emit("cancel.decode.resumed.reason", cd_resumed.reason)?
  emit("cancel.decode.resumed.logits", cd_resumed.logits)?
  let cd_full = generation.generate(tok_gen, cfg, quant, weights, cd.prompt, cd_resume_opts, dev)?
  emit("cancel.decode.full.tokens", cd_full.tokens)?
  emit("cancel.decode.full.text", cd_full.text)?
  emit("cancel.decode.full.reason", cd_full.reason)?
  emit("cancel.decode.full.logits", cd_full.logits)?
} else {
  let empty = generation.cache_empty(cfg)

  ## Metal cached equivalence.
  let seq = fixtures.cached.seq
  let prefill = generation.forward_cached(cfg, quant, weights, seq, empty, dev)?
  emit("metal.cached.prefill.logits", prefill.logits)?
  var cache = generation.cache_empty(cfg)
  let head = generation.forward_cached(cfg, quant, weights, seq[0..fixtures.cached.prefix], cache, dev)?
  cache = head.cache
  var logits = head.logits
  for position in range(fixtures.cached.prefix, seq.len()) {
    let out = generation.forward_cached(cfg, quant, weights, [seq.get(position)?], cache, dev)?
    cache = out.cache
    logits = out.logits
  }
  emit("metal.cached.decode.logits", logits)?
  let graph_logits = glimmer.forward(cfg, quant, weights, seq, dev)?
  tensor.eval(graph_logits)?
  let all_values = tensor.read_f32(graph_logits)?
  let start = (seq.len() - 1) * cfg.vocab_size
  emit("metal.cached.graph.logits", all_values[start..all_values.len()])?
  tensor.close(graph_logits)?

  ## Metal batched equivalence.
  let batch = fixtures.batch
  let pre_a = generation.forward_cached(cfg, quant, weights, batch.lane_a, empty, dev)?
  let pre_b = generation.forward_cached(cfg, quant, weights, batch.lane_b, empty, dev)?
  var lane_a = generation.Lane(cache: pre_a.cache, logits: pre_a.logits)
  var lane_b = generation.Lane(cache: pre_b.cache, logits: pre_b.logits)
  var tokens_a: List[Int] = []
  var tokens_b: List[Int] = []
  for step in range(batch.steps) {
    let pick_a = generation.argmax_index(lane_a.logits)?
    let pick_b = generation.argmax_index(lane_b.logits)?
    tokens_a += [pick_a]
    tokens_b += [pick_b]
    let lanes = generation.decode_batch(cfg, quant, weights, [lane_a, lane_b], [pick_a, pick_b], dev)?
    lane_a = lanes.get(0)?
    lane_b = lanes.get(1)?
  }
  emit("metal.batch.lane.0.tokens", tokens_a)?
  emit("metal.batch.lane.1.tokens", tokens_b)?
  emit("metal.batch.lane.0.logits", lane_a.logits)?
  emit("metal.batch.lane.1.logits", lane_b.logits)?
  ## Greedy decode must produce the same tokens as the logits path, without host logits rows.
  var gl_a = generation.Lane(cache: pre_a.cache, logits: [], argmax: pre_a.argmax)
  var gl_b = generation.Lane(cache: pre_b.cache, logits: [], argmax: pre_b.argmax)
  var g_a: List[Int] = []
  var g_b: List[Int] = []
  for step in range(batch.steps) {
    g_a += [gl_a.argmax]
    g_b += [gl_b.argmax]
    let gl_next = generation.decode_batch_greedy(cfg, quant, weights, [gl_a, gl_b],
                                                 [gl_a.argmax, gl_b.argmax], dev)?
    gl_a = gl_next.get(0)?
    gl_b = gl_next.get(1)?
  }
  emit("metal.greedy.lane.0.tokens", g_a)?
  emit("metal.greedy.lane.1.tokens", g_b)?
  emit("metal.greedy.lane.0.argmax", gl_a.argmax)?
  emit("metal.greedy.lane.1.argmax", gl_b.argmax)?
  emit("metal.greedy.lane.0.logits_empty", gl_a.logits.len())?
  emit("metal.greedy.lane.1.logits_empty", gl_b.logits.len())?
  ## Metal mixed continuous batching: one forward with a 3-row chunk lane and a 1-row decode
  ## lane equals the serial forwards; greedy path returns the same argmax without logits rows.
  let mx_seq = fixtures.cached.seq
  let mx_a0 = generation.forward_cached(cfg, quant, weights, mx_seq[0..3], empty, dev)?
  let mx_b0 = generation.forward_cached(cfg, quant, weights, mx_seq[0..3], empty, dev)?
  let mx_rows_a = mx_seq[3..6]
  let mx_rows_b = [mx_seq.get(3)?]
  let mx_out = generation.forward_lanes(cfg, quant, weights, [mx_a0.cache, mx_b0.cache],
                                        [mx_rows_a, mx_rows_b], dev, true)?
  let mx_sa = generation.forward_cached(cfg, quant, weights, mx_rows_a, mx_a0.cache, dev)?
  let mx_sb = generation.forward_cached(cfg, quant, weights, mx_rows_b, mx_b0.cache, dev)?
  emit("metal.mixed.lane.0.logits", mx_out.get(0)?.logits)?
  emit("metal.mixed.lane.1.logits", mx_out.get(1)?.logits)?
  emit("metal.mixed.serial.0.logits", mx_sa.logits)?
  emit("metal.mixed.serial.1.logits", mx_sb.logits)?
  emit("metal.mixed.lane.0.argmax", mx_out.get(0)?.argmax)?
  emit("metal.mixed.lane.1.argmax", mx_out.get(1)?.argmax)?
  emit("metal.mixed.serial.0.argmax", mx_sa.argmax)?
  emit("metal.mixed.serial.1.argmax", mx_sb.argmax)?
  emit("metal.mixed.lane.0.offset", mx_out.get(0)?.cache.offset)?
  emit("metal.mixed.lane.1.offset", mx_out.get(1)?.cache.offset)?
  let mx_g = generation.forward_lanes(cfg, quant, weights, [mx_a0.cache, mx_b0.cache],
                                      [mx_rows_a, mx_rows_b], dev, false)?
  emit("metal.mixed.greedy.0.argmax", mx_g.get(0)?.argmax)?
  emit("metal.mixed.greedy.1.argmax", mx_g.get(1)?.argmax)?
  emit("metal.mixed.greedy.0.logits_len", mx_g.get(0)?.logits.len())?
  emit("metal.mixed.greedy.1.logits_len", mx_g.get(1)?.logits.len())?
  for lane_index in [0, 1] {
    let prompt = if lane_index == 0 { batch.lane_a } else { batch.lane_b }
    var lane_cache = generation.cache_empty(cfg)
    let pre = generation.forward_cached(cfg, quant, weights, prompt, lane_cache, dev)?
    lane_cache = pre.cache
    var lane_logits = pre.logits
    var seq_tokens: List[Int] = []
    for step in range(batch.steps) {
      let pick = generation.argmax_index(lane_logits)?
      seq_tokens += [pick]
      let out = generation.forward_cached(cfg, quant, weights, [pick], lane_cache, dev)?
      lane_cache = out.cache
      lane_logits = out.logits
    }
    emit(f"metal.batch.seq.lane.{lane_index}.tokens", seq_tokens)?
    emit(f"metal.batch.seq.lane.{lane_index}.logits", lane_logits)?
    let full_seq = prompt + seq_tokens
    let full_logits = glimmer.forward(cfg, quant, weights, full_seq, dev)?
    tensor.eval(full_logits)?
    let full_all = tensor.read_f32(full_logits)?
    emit(f"metal.batch.full.lane.{lane_index}.logits",
         full_all[full_all.len() - cfg.vocab_size..full_all.len()])?
    tensor.close(full_logits)?
  }
}

root.close()?
