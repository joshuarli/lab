##! Manual real-checkpoint chunked-prefill probe: emits probe.<case>/<chunk> rows with the
##! same probe ids and row receipt shape as glimmer_real_speed.py.
##!
##! Run in a directory holding config.json, tokenizer.json, cases.json (from
##! glimmer_real_speed.py cases) and receipts.json, with the server modules copied next to it:
##!   xsh glimmer_real_probe.xsh gpu /path/to/model > actual.jsonl

use server
use tokenizer
use glimmer
use generation

type CaseBody = {name: Str, body: Str, chunks: List[Int]?}
type CaseSet = {current_date: Str, chunks: List[Int], decode: Int, cases: List[CaseBody]}
type Receipts = {probes: List[Int]}

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print --flush (name + " " + json.encode(value)?)
}

proc ids_sha256(ids: List[Int]) -> Result[Str, Error] {
  let encoded = json.encode(ids)?
  Ok(hash.sha256(bytes.from_text(encoded)).hex())
}

proc row_receipt(row: List[Float], probes: List[Int]) -> Result[Map[Str, Any], Error] {
  var ids: List[Int] = []
  var vals: List[Float] = []
  var threshold = -1.0e30
  for i in range(row.len()) {
    let v = row.get(i)?
    if v > threshold {
      var at = ids.len()
      while at > 0 and vals.get(at - 1)? < v {
        at -= 1
      }
      ids = ids[0..at] + [i] + ids[at..ids.len()]
      vals = vals[0..at] + [v] + vals[at..vals.len()]
      if ids.len() > 16 {
        ids = ids[0..16]
        vals = vals[0..16]
      }
      if ids.len() == 16 {
        threshold = vals.get(15)?
      }
    }
  }
  var top: List[List[Any]] = []
  for k in range(ids.len()) {
    top += [[ids.get(k)?, vals.get(k)?]]
  }
  var probes_out: Map[Str, Float] = map.empty()
  for id in probes {
    probes_out = probes_out.set(f"{id}", row.get(id)?)
  }
  let best = ids.get(0)?
  Ok({argmax: best, margin: vals.get(0)? - vals.get(1)?, top: top, probes: probes_out})
}

proc prompt_of(body: Str, today: Str, tok: tokenizer.Tokenizer) -> Result[List[Int], Error] {
  let parsed = server.parse_wire_chat_request(body)?
  let request = server.ChatRequest(model: parsed.model, messages: parsed.messages, stream: parsed.stream,
    max_tokens: parsed.max_tokens, temperature: parsed.temperature, top_p: parsed.top_p,
    top_k: parsed.top_k, seed: parsed.seed, stop: parsed.stop,
    reasoning_effort: parsed.reasoning_effort, preserve_thinking: parsed.preserve_thinking,
    enable_thinking: parsed.enable_thinking, tools: parsed.tools, real_messages: parsed.real_messages,
    real_tools: parsed.real_tools, response_format: parsed.response_format, current_date: today)
  server.request_prompt(tok, request)
}

proc chunked_last(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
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
  let root = fs.open_root(p".")?
  let cfg_text = root.read_text(p"config.json")?
  let cfg = glimmer.parse_config(cfg_text)?
  let quant = glimmer.parse_quant(cfg_text)?
  let tok = tokenizer.parse_glimmer_tokenizer(root.read_text(p"tokenizer.json")?)?
  let cases = json.decode(root.read_text(p"cases.json")?)?.require(CaseSet)?
  let probes = json.decode(root.read_text(p"receipts.json")?)?.require(Receipts)?.probes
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
  for entry in cases.cases {
    let prompt = prompt_of(entry.body, cases.current_date, tok)?
    let digest = ids_sha256(prompt)?
    let chunk_list = entry.chunks ?? cases.chunks
    for chunk in chunk_list {
      let started = time.now()
      let row = chunked_last(cfg, quant, weights, prompt, chunk, device)?
      let ms = time.now() - started
      emit(f"probe.{entry.name}/{chunk}", {tokens: prompt.len(), prompt_sha256: digest, prefill_ms: ms,
        last: row_receipt(row, probes)?})?
    }
  }
  Ok(())
}
