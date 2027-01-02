##! Glimmer stateful generation policy: template, channels, caches, sampling, grammar.

use glimmer
use tokenizer

## One tool definition rendered into a system prompt.
export type ToolDef = {name: Str, description: Str, parameters: Str}

## One assistant tool call: tool name and ordered string arguments.
export type ToolCall = {name: Str, arguments: Map[Str, Str]}

## One chat message in the frozen synthetic template policy.
export type Message = {
  role: Str,
  content: Str?,
  reasoning: Str?,
  recipient: Str?,
  tool_calls: List[ToolCall]?,
}

## Template options for the frozen synthetic Glimmer channel policy.
export type TemplateOptions = {
  tools: List[ToolDef]?,
  enable_thinking: Bool?,
  reasoning_effort: Str?,
  preserve_thinking: Bool?,
  add_generation_prompt: Bool?,
}

pure valid_token(name: Str) -> Bool {
  if name == "" {
    return false
  }
  for ch in name {
    if ch == " " or ch == "\n" or ch == "<" or ch == ">" or ch == "|" {
      return false
    }
  }
  true
}

pure channel_header(role: Str, recipient: Str?) -> Str {
  var out = "<|start|>" + role
  if let target = recipient {
    if target != "" {
      out += " to=" + target
    }
  }
  out + "<|message|>"
}

pure tool_block(tools: List[ToolDef]) -> Str {
  var out = "<atem:function_definitions>"
  for tool in tools {
    out += "\n<atem:function name=\"" + tool.name + "\">" + tool.description
    out += "<atem:parameters>" + tool.parameters + "</atem:parameters></atem:function>"
  }
  out + "\n</atem:function_definitions>"
}

pure reasoning_directive(effort: Str) -> Str {
  if effort == "low" {
    "\n\n# Reasoning\nEffort: low. Think briefly in the to=self channel."
  } else {
    "\n\n# Reasoning\nEffort: high. Think carefully in the to=self channel."
  }
}

pure invoke_block(call: ToolCall) -> Result[Str, Error] {
  var out = "<atem:invoke name=\"" + call.name + "\">"
  for key in call.arguments.keys() {
    if !valid_token(key) {
      return Err(error.failure("template-tool-call"))
    }
    let value = call.arguments.get(key)?
    out += "<atem:parameter name=\"" + key + "\">" + value + "</atem:parameter>"
  }
  Ok(out + "</atem:invoke>")
}

## Render chat messages under the frozen synthetic Glimmer channel policy.
export proc render_chat(messages: List[Message], options: TemplateOptions) -> Result[Str, Error] {
  var tools: List[ToolDef] = []
  if let value = options.tools {
    tools = value
  }
  var enable_thinking = true
  if let value = options.enable_thinking {
    enable_thinking = value
  }
  var effort = "high"
  if let value = options.reasoning_effort {
    effort = value
  }
  var preserve_thinking = false
  if let value = options.preserve_thinking {
    preserve_thinking = value
  }
  var add_generation_prompt = true
  if let value = options.add_generation_prompt {
    add_generation_prompt = value
  }
  if effort != "low" and effort != "high" {
    return Err(error.failure("template-effort"))
  }
  var out = ""
  for index in range(messages.len()) {
    let message = messages.get(index)?
    if message.recipient != null {
      if !valid_token(message.recipient ?? "") {
        return Err(error.failure("template-recipient"))
      }
    }
    if message.role == "system" {
      if index != 0 {
        return Err(error.failure("template-system-order"))
      }
      var body = message.content ?? ""
      if tools.len() > 0 {
        body += "\n\n" + tool_block(tools)
      }
      if enable_thinking {
        body += reasoning_directive(effort)
      }
      out += channel_header("system", null) + body + "<|eom|>"
    } else if message.role == "user" {
      if message.content == null {
        return Err(error.failure("template-empty-user"))
      }
      out += channel_header("user", message.recipient) + (message.content ?? "") + "<|eom|>"
    } else if message.role == "assistant" {
      var calls: List[ToolCall] = []
      if let value = message.tool_calls {
        calls = value
      }
      let content = message.content ?? ""
      let reasoning = message.reasoning ?? ""
      if content == "" and reasoning == "" and calls.len() == 0 {
        return Err(error.failure("template-empty-assistant"))
      }
      if enable_thinking and reasoning != "" and (preserve_thinking or index == messages.len() - 1) {
        out += channel_header("assistant", "self") + reasoning + "<|eom|>"
      }
      if content != "" {
        out += channel_header("assistant", message.recipient) + content + "<|eom|>"
      }
      for call in calls {
        if !valid_token(call.name) {
          return Err(error.failure("template-tool-call"))
        }
        out += channel_header("assistant", call.name) + invoke_block(call)? + "<|eom|>"
      }
    } else if message.role == "tool" {
      if message.content == null {
        return Err(error.failure("template-empty-tool"))
      }
      let recipient = message.recipient ?? "assistant"
      out += channel_header("tool", recipient) + (message.content ?? "") + "<|eom|>"
    } else {
      return Err(error.failure("template-role"))
    }
  }
  if add_generation_prompt {
    if enable_thinking {
      out += "<|start|>assistant"
    } else {
      out += "<|start|>assistant<|message|>"
    }
  }
  Ok(out)
}

## Streaming channel splitter state.
export type ChannelState = {
  buffer: Str,
  channel: Str,
  head: Str,
  think_open: Bool,
  stopped: Bool,
}

## One channel splitter step: the next state and stream/visible deltas.
export type ChannelDelta = {state: ChannelState, stream: Str, visible: Str}

pure channel_markers() -> List[Str] {
  ["<|start|>", "<|message|>", "<|eom|>", "<|eot|>", "<|end_of_text|>"]
}

## Fresh channel splitter state.
export proc channel_new() -> ChannelState {
  ChannelState(buffer: "", channel: "", head: "", think_open: false, stopped: false)
}

# Byte-wise prefix comparison: a suffix may start inside a multi-byte UTF-8 character, so the
# scan never slices text at an arbitrary byte offset.
pure bytes_prefix_eq(prefix: Str, text: Str, start: Int, count: Int) -> Bool {
  var i = 0
  while i < count {
    if (prefix.byte_at(i) ?? -1) != (text.byte_at(start + i) ?? -2) {
      return false
    }
    i += 1
  }
  true
}

pure partial_suffix_len(text: Str) -> Int {
  let n = text.byte_len()
  var max_len = n
  if max_len > 14 {
    max_len = 14
  }
  let markers = channel_markers()
  var size = max_len
  while size > 0 {
    for marker in markers {
      if marker.byte_len() >= size and bytes_prefix_eq(marker, text, n - size, size) {
        return size
      }
    }
    size -= 1
  }
  0
}

pure is_word_byte(value: Int) -> Bool {
  (value >= 48 and value <= 57) or (value >= 65 and value <= 90) or (value >= 97 and value <= 122) or value == 95
}

pure is_space_byte(value: Int) -> Bool {
  value == 32 or value == 9 or value == 10 or value == 11 or value == 12 or value == 13
}

pure recipient_from_head(head: Str) -> Str? {
  let n = head.byte_len()
  var start = 0
  while start + 3 <= n {
    if bytes_prefix_eq("to=", head, start, 3) {
      var boundary = start == 0
      if start > 0 {
        let before = head.byte_at(start - 1) ?? 0
        if !is_word_byte(before) {
          boundary = true
        }
      }
      if boundary {
        var end = start + 3
        while end < n {
          let value = head.byte_at(end) ?? 0
          if is_space_byte(value) or value == 60 {
            break
          }
          end += 1
        }
        if end > start + 3 {
          return head.byte_slice(start + 3, end - start - 3)
        }
      }
    }
    start += 1
  }
  null
}

proc close_channel(state: ChannelState) -> ChannelDelta {
  var stream_out = ""
  var think_open = state.think_open
  if think_open {
    stream_out = "</think>"
    think_open = false
  }
  let next = ChannelState(buffer: state.buffer, channel: "", head: "", think_open: think_open, stopped: state.stopped)
  ChannelDelta(state: next, stream: stream_out, visible: stream_out)
}

proc emit_body(state: ChannelState, text: Str) -> ChannelDelta {
  if text == "" {
    ChannelDelta(state: state, stream: "", visible: "")
  } else if state.channel == "text" or state.channel == "thinking" {
    ChannelDelta(state: state, stream: text, visible: text)
  } else if state.channel == "tool" {
    ChannelDelta(state: state, stream: "", visible: "")
  } else {
    let head = state.head + text
    if head.count_chars() > 96 {
      let next = ChannelState(buffer: state.buffer, channel: "text", head: "", think_open: state.think_open, stopped: state.stopped)
      ChannelDelta(state: next, stream: head, visible: head)
    } else {
      let next = ChannelState(buffer: state.buffer, channel: state.channel, head: head, think_open: state.think_open, stopped: state.stopped)
      ChannelDelta(state: next, stream: "", visible: "")
    }
  }
}

proc handle_marker(state: ChannelState, marker: Str) -> ChannelDelta {
  if marker == "<|message|>" {
    let recipient = recipient_from_head(state.head)
    if recipient == "self" {
      var stream_out = ""
      var think_open = state.think_open
      if !think_open {
        stream_out = "<think>"
        think_open = true
      }
      let next = ChannelState(buffer: state.buffer, channel: "thinking", head: "", think_open: think_open, stopped: state.stopped)
      ChannelDelta(state: next, stream: stream_out, visible: stream_out)
    } else if recipient == "user" or recipient == null {
      var stream_out = ""
      var think_open = state.think_open
      if think_open {
        stream_out = "</think>"
        think_open = false
      }
      let next = ChannelState(buffer: state.buffer, channel: "text", head: "", think_open: think_open, stopped: state.stopped)
      ChannelDelta(state: next, stream: stream_out, visible: stream_out)
    } else {
      var stream_out = ""
      var think_open = state.think_open
      if think_open {
        stream_out = "</think>"
        think_open = false
      }
      let next = ChannelState(buffer: state.buffer, channel: "tool", head: "", think_open: think_open, stopped: state.stopped)
      ChannelDelta(state: next, stream: stream_out, visible: stream_out)
    }
  } else if marker == "<|eom|>" {
    close_channel(state)
  } else if marker == "<|eot|>" or marker == "<|end_of_text|>" {
    let closed = close_channel(state)
    let next = ChannelState(buffer: closed.state.buffer, channel: closed.state.channel,
                            head: closed.state.head, think_open: closed.state.think_open, stopped: true)
    ChannelDelta(state: next, stream: closed.stream, visible: closed.visible)
  } else {
    close_channel(state)
  }
}

## Feed one text delta into the channel splitter, returning stream and visible deltas.
export proc channel_feed(state: ChannelState, text: Str) -> Result[ChannelDelta, Error] {
  if text == "" {
    return Ok(ChannelDelta(state: state, stream: "", visible: ""))
  }
  let markers = channel_markers()
  var buffer = state.buffer + text
  var current = ChannelState(buffer: buffer, channel: state.channel, head: state.head,
                             think_open: state.think_open, stopped: state.stopped)
  var stream_out = ""
  var visible = ""
  while true {
    var first_index = -1
    var first_marker = ""
    for marker in markers {
      if let index = buffer.find(marker) {
        if first_index < 0 or index < first_index {
          first_index = index
          first_marker = marker
        }
      }
    }
    if first_index < 0 {
      break
    }
    let body = buffer.byte_slice(0, first_index)
    let emitted = emit_body(current, body)
    stream_out += emitted.stream
    visible += emitted.visible
    let handled = handle_marker(emitted.state, first_marker)
    stream_out += handled.stream
    visible += handled.visible
    current = ChannelState(buffer: "", channel: handled.state.channel, head: handled.state.head,
                           think_open: handled.state.think_open, stopped: handled.state.stopped)
    buffer = buffer.byte_slice(first_index + first_marker.byte_len())
  }
  let keep = partial_suffix_len(buffer)
  let ready = buffer.byte_slice(0, buffer.byte_len() - keep)
  buffer = buffer.byte_slice(buffer.byte_len() - keep)
  let emitted = emit_body(current, ready)
  stream_out += emitted.stream
  visible += emitted.visible
  let next = ChannelState(buffer: buffer, channel: emitted.state.channel, head: emitted.state.head,
                          think_open: emitted.state.think_open, stopped: emitted.state.stopped)
  Ok(ChannelDelta(state: next, stream: stream_out, visible: visible))
}

## Flush the channel splitter at end of generation.
export proc channel_finish(state: ChannelState) -> Result[ChannelDelta, Error] {
  var stream_out = ""
  var visible = ""
  let emitted = emit_body(state, state.buffer)
  stream_out += emitted.stream
  visible += emitted.visible
  var channel = emitted.state.channel
  var head = emitted.state.head
  var think_open = emitted.state.think_open
  if head != "" {
    stream_out += head
    visible += head
    head = ""
    channel = "text"
  }
  if think_open {
    stream_out += "</think>"
    visible += "</think>"
    think_open = false
  }
  let next = ChannelState(buffer: "", channel: channel, head: head, think_open: think_open, stopped: emitted.state.stopped)
  Ok(ChannelDelta(state: next, stream: stream_out, visible: visible))
}

## One sampler configuration.
export type Sampler = {temperature: Float, top_k: Int, top_p: Float}

## Deterministic PRNG state (xorshift64 word).
export type Rng = {state: Int}

## One sampling result: the chosen token id and the advanced PRNG state.
export type SampleResult = {token: Int, rng: Rng}

pure rng_step(state: Int) -> Int {
  var value = state
  value = value.word_xor(value.word_shl(13))
  value = value.word_xor(value.word_shr(7))
  value = value.word_xor(value.word_shl(17))
  value
}

## Build a PRNG state from a nonzero seed.
export proc rng_new(seed: Int) -> Result[Rng, Error] {
  if seed == 0 {
    return Err(error.failure("sampling-seed"))
  }
  Ok(Rng(state: seed))
}

## Validate sampler parameters.
export proc validate_sampler(sampler: Sampler) -> Result[Unit, Error] {
  if sampler.temperature < 0.0 {
    return Err(error.failure("sampling-temperature"))
  }
  if sampler.top_k < 0 {
    return Err(error.failure("sampling-top-k"))
  }
  if sampler.top_p <= 0.0 or sampler.top_p > 1.0 {
    return Err(error.failure("sampling-top-p"))
  }
  Ok(())
}

## Index of the largest logit; ties return the lowest index.
export proc argmax_index(logits: List[Float]) -> Result[Int, Error] {
  if logits.len() == 0 {
    return Err(error.failure("sampling-logits"))
  }
  # `for value in list` skips the per-element get call: 12 ms instead of 40 ms for the 202048-logit
  # row of Glimmer (measured with row_bench.xsh). Strict `>` keeps the lowest index on ties.
  var best = 0
  var best_value = -1.0e300
  var index = 0
  for value in logits {
    if value > best_value {
      best_value = value
      best = index
    }
    index += 1
  }
  Ok(best)
}

## Greedy pick from the argmax already computed on the device by forward_cached.
export proc sample_greedy(sampler: Sampler, rng: Rng, greedy: Int) -> Result[SampleResult, Error] {
  validate_sampler(sampler)?
  if greedy < 0 {
    return Err(error.failure("sampling-greedy"))
  }
  Ok(SampleResult(token: greedy, rng: rng))
}

## Apply a grammar mask: allowed token ids keep their logit, others become -1e30.
export proc grammar_apply(logits: List[Float], allowed: List[Int]) -> List[Float] {
  let allow = allowed.to_set()
  var out: List[Float] = []
  for i in range(logits.len()) {
    if i in allow {
      out += [logits.get(i)?]
    } else {
      out += [-1.0e30]
    }
  }
  out
}

## Sample one token from logits under temperature, top-k and top-p.
export proc sample(logits: List[Float], sampler: Sampler, rng: Rng) -> Result[SampleResult, Error] {
  validate_sampler(sampler)?
  if logits.len() == 0 {
    return Err(error.failure("sampling-logits"))
  }
  if sampler.temperature == 0.0 {
    let picked = argmax_index(logits)?
    return Ok(SampleResult(token: picked, rng: rng))
  }
  let count = logits.len()
  var scaled: List[Float] = []
  for value in logits {
    scaled += [value / sampler.temperature]
  }
  var remaining = count
  if sampler.top_k > 0 and sampler.top_k < count {
    remaining = sampler.top_k
  }
  var order: List[Int] = []
  var used: List[Bool] = [false for i in range(count)]
  for k in range(remaining) {
    var best_index = -1
    var best_value = 0.0
    for i in range(count) {
      if !(used.get(i)?) {
        let value = scaled.get(i)?
        if best_index < 0 or value > best_value {
          best_index = i
          best_value = value
        }
      }
    }
    used[best_index] = true
    order += [best_index]
  }
  let max_value = scaled.get(order.get(0)?)?
  var exps: List[Float] = []
  var total = 0.0
  for index in order {
    let e = (scaled.get(index)? - max_value).exp()
    exps += [e]
    total += e
  }
  var probs: List[Float] = []
  var kept: List[Int] = []
  var cumulative = 0.0
  var nucleus_done = false
  for j in range(order.len()) {
    if !nucleus_done {
      let p = exps.get(j)? / total
      probs += [p]
      kept += [order.get(j)?]
      cumulative += p
      if sampler.top_p < 1.0 and cumulative >= sampler.top_p {
        nucleus_done = true
      }
    }
  }
  var total2 = 0.0
  for p in probs {
    total2 += p
  }
  let state = rng_step(rng.state)
  let unit = (state.word_shr(11)).float() * (1.0 / 9007199254740992.0)
  var acc = 0.0
  var chosen = kept.get(kept.len() - 1)?
  for j in range(probs.len()) {
    acc += probs.get(j)? / total2
    if unit < acc {
      chosen = kept.get(j)?
      break
    }
  }
  Ok(SampleResult(token: chosen, rng: Rng(state: state)))
}

## One layer's KV cache: stored keys and values ([length, kv_heads, head_dim]) and length.
export type LayerCache = {keys: Tensor?, values: Tensor?, length: Int}

## The model KV cache: per-layer entries and the absolute token offset.
export type Cache = {layers: List[LayerCache], offset: Int}

## One cached forward chunk: the updated cache and last-position logits row.
export type Chunk = {cache: Cache, logits: List[Float], argmax: Int}

## Empty cache for a config.
export proc cache_empty(cfg: glimmer.Config) -> Cache {
  var layers: List[LayerCache] = []
  for i in range(cfg.num_hidden_layers) {
    layers += [LayerCache(keys: null, values: null, length: 0)]
  }
  Cache(layers: layers, offset: 0)
}

## Close a cache's KV tensors. Call it on the old cache right after a chunk replaces it: XSH keeps
## capability handles until their scope exits, so a per-chunk cache replacement otherwise holds
## every earlier chunk's KV arrays (a 16K chunk-64 prefill accumulated 29 GB that way).
export proc cache_close(cache: Cache) -> Result[Unit, Error] {
  for layer in cache.layers {
    if let keys = layer.keys {
      tensor.close(keys)?
    }
    if let values = layer.values {
      tensor.close(values)?
    }
  }
  Ok(())
}

proc same_opt(a: Tensor, b: Tensor?) -> Result[Bool, Error] {
  if let other = b {
    tensor.same(a, other)
  } else {
    Ok(false)
  }
}

## Close the KV tensors a cache replacement left behind, skipping handles the fresh cache still
## shares: a full-attention buffer is appended in place and is the same handle across steps.
export proc cache_retire(prior: Cache, next: Cache) -> Result[Unit, Error] {
  for li in range(prior.layers.len()) {
    let old = prior.layers.get(li)?
    if li < next.layers.len() {
      let fresh = next.layers.get(li)?
      if let old_keys = old.keys {
        let shared = same_opt(old_keys, fresh.keys)?
        if !shared {
          tensor.close(old_keys)?
        }
      }
      if let old_values = old.values {
        let shared = same_opt(old_values, fresh.values)?
        if !shared {
          tensor.close(old_values)?
        }
      }
    }
  }
  Ok(())
}

const KV_CAP_STEP = 2048

## Rounded full-attention KV buffer capacity for `need` positions.
export pure kv_capacity(need: Int) -> Int {
  ((need + KV_CAP_STEP - 1) / KV_CAP_STEP) * KV_CAP_STEP
}

# Append n rows (head-first update [kv_heads, n, dim]) at `positions` of a preallocated head-first
# full-attention buffer [kv_heads, capacity, dim] in the model dtype. The append is in place when
# the buffer has room (tensor.kv_append frees the previous array handle, so MLX donates the
# buffer; a per-step concat copied the whole cache: 155 ms at 128K across 13 layers); when the
# buffer is full a grown buffer is allocated and the old positions copied over.
proc kv_append_buffer(buffer: Tensor?, positions: Int, update: Tensor, n: Int, kv_heads: Int, dim: Int,
                      dtype: Str, device: Str) -> Result[Tensor, Error] {
  if buffer != null {
    let existing = buffer
    let cap = tensor.shape(existing)?.get(1)?
    if positions + n <= cap {
      tensor.kv_append(existing, update, 1, positions)?
      return Ok(existing)
    }
    let target = tensor.zeros([kv_heads, kv_capacity(positions + n), dim], dtype, device)?
    if positions > 0 {
      let old_part = tensor.slice(existing, 1, 0, positions)?
      tensor.kv_append(target, old_part, 1, 0)?
    }
    tensor.kv_append(target, update, 1, positions)?
    return Ok(target)
  }
  let fresh = tensor.zeros([kv_heads, kv_capacity(n), dim], dtype, device)?
  tensor.kv_append(fresh, update, 1, positions)?
  Ok(fresh)
}

proc chunk_mask(n: Int, stored: Int, offset: Int, window: Int, full: Bool, device: Str) -> Result[Tensor, Error] {
  var values: List[Float] = []
  let base = offset + n - stored
  for i in range(n) {
    let position = offset + i
    for j in range(stored) {
      let key_position = base + j
      var visible = key_position <= position
      if visible and !full and (position - key_position >= window) {
        visible = false
      }
      if visible {
        values += [0.0]
      } else {
        values += [-1.0e30]
      }
    }
  }
  tensor.from_f32([n, stored], values, device)
}

# Full-attention path over head-first KV ([kv_heads, length, dim]): sdpa reads the cache
# directly, so a decode step only concatenates on axis 1 instead of copying it through a
# per-step transpose.
proc full_attention_hf(q_h: Tensor, keys_hf: Tensor, values_hf: Tensor, n: Int, heads: Int,
                       kv_heads: Int, dim: Int, scale: Float) -> Result[Tensor, Error] {
  let k_shape = tensor.shape(keys_hf)?
  let len_all = k_shape.get(1)?
  let q4 = tensor.reshape(q_h, [1, heads, n, dim])?
  let k4 = tensor.reshape(keys_hf, [1, kv_heads, len_all, dim])?
  let v4 = tensor.reshape(values_hf, [1, kv_heads, len_all, dim])?
  let context4 = tensor.sdpa_windowed(q4, k4, v4, scale, -1)?
  let context_t = tensor.transpose(context4, [0, 2, 1, 3])?
  tensor.reshape(context_t, [n, heads * dim])
}

proc donor_window_attention(q_ready: Tensor, keys_all: Tensor, values_all: Tensor, old_len: Int, n: Int,
                           heads: Int, kv_heads: Int, dim: Int, window: Int, scale: Float) -> Result[Tensor, Error] {
  let keep_old = if window < 0 { old_len } else if old_len > window - 1 { window - 1 } else { old_len }
  let len_all = old_len + n
  var keys_attn = keys_all
  var values_attn = values_all
  if old_len > keep_old {
    keys_attn = tensor.slice(keys_all, 0, old_len - keep_old, len_all)?
    values_attn = tensor.slice(values_all, 0, old_len - keep_old, len_all)?
  }
  let kept = keep_old + n
  let q4 = tensor.reshape(tensor.transpose(q_ready, [1, 0, 2])?, [1, heads, n, dim])?
  let k4 = tensor.reshape(tensor.transpose(keys_attn, [1, 0, 2])?, [1, kv_heads, kept, dim])?
  let v4 = tensor.reshape(tensor.transpose(values_attn, [1, 0, 2])?, [1, kv_heads, kept, dim])?
  let context4 = tensor.sdpa_windowed(q4, k4, v4, scale, window)?
  let context_t = tensor.transpose(context4, [0, 2, 1, 3])?
  tensor.reshape(context_t, [n, heads * dim])
}

# Sliding-window caches are head-first rings [kv_heads, window, dim]: absolute position p lives
# in slot p % window. A single-token step writes its key/value row in place with
# tensor.kv_append and sdpa reads the ring directly (one query over the rotated window is the
# same key set), so no concat, slice or transpose of the window is needed. Slots not yet written
# are zero and never attended.

# Temporal-order head-first view of a sliding ring holding `offset` positions: [kv_heads,
# min(offset, window), dim] with the oldest position first.
proc ring_temporal(ring: Tensor, offset: Int, window: Int) -> Result[Tensor, Error] {
  if offset <= window {
    return Ok(tensor.slice(ring, 1, 0, offset)?)
  }
  let start = offset % window
  if start == 0 {
    return Ok(ring)
  }
  tensor.concatenate([tensor.slice(ring, 1, start, window)?, tensor.slice(ring, 1, 0, start)?], 1)
}

# Write the head-first rows [kv_heads, n, dim] of positions offset..offset+n-1 into the ring in
# place; only the last min(n, window) rows survive in the window. At most two appends.
proc ring_write(ring: Tensor, update_hf: Tensor, n: Int, offset: Int, window: Int) -> Result[Unit, Error] {
  let kept = if n > window { window } else { n }
  let skip = n - kept
  let first_slot = (offset + skip) % window
  let first = if kept < window - first_slot { kept } else { window - first_slot }
  let head = tensor.slice(update_hf, 1, skip, skip + first)?
  tensor.kv_append(ring, head, 1, first_slot)?
  if first < kept {
    let rest = tensor.slice(update_hf, 1, skip + first, n)?
    tensor.kv_append(ring, rest, 1, 0)?
  }
  Ok(())
}

type SlideOut = {layer: LayerCache, joined: Tensor}

# One single-token sliding-window step: rope, in-place ring write and windowed causal attention
# over the ring (bf16 path) or over the temporal window with an explicit mask (f32 path).
proc sliding_step(cfg: glimmer.Config, q_row: Tensor, k_row: Tensor, v_row: Tensor, old: LayerCache,
                  offset: Int, theta: Float, device: Str) -> Result[SlideOut, Error] {
  let heads = cfg.num_attention_heads
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  let window = cfg.sliding_window
  let attn_scale = 1.0 / dim.float().sqrt()
  let total = offset + 1
  let stored_len = if total > window { window } else { total }
  if cfg.dtype == "bf16" {
    var q_hf = tensor.transpose(q_row, [1, 0, 2])?
    var k_hf = tensor.transpose(k_row, [1, 0, 2])?
    if theta > 0.0 {
      q_hf = glimmer.rope(q_hf, theta, offset)?
      k_hf = glimmer.rope(k_hf, theta, offset)?
    }
    let v_hf = tensor.transpose(v_row, [1, 0, 2])?
    let keys_ring = if let existing = old.keys { existing } else { tensor.zeros([kv_heads, window, dim], "bf16", device)? }
    let values_ring = if let existing = old.values { existing } else { tensor.zeros([kv_heads, window, dim], "bf16", device)? }
    let slot = offset % window
    tensor.kv_append(keys_ring, k_hf, 1, slot)?
    tensor.kv_append(values_ring, v_hf, 1, slot)?
    let layer = LayerCache(keys: keys_ring, values: values_ring, length: stored_len)
    var k_view = keys_ring
    if total <= window {
      k_view = tensor.slice(keys_ring, 1, 0, total)?
    }
    var v_view = values_ring
    if total <= window {
      v_view = tensor.slice(values_ring, 1, 0, total)?
    }
    let q4 = tensor.reshape(q_hf, [1, heads, 1, dim])?
    let k4 = tensor.reshape(k_view, [1, kv_heads, stored_len, dim])?
    let v4 = tensor.reshape(v_view, [1, kv_heads, stored_len, dim])?
    let context4 = tensor.sdpa_windowed(q4, k4, v4, attn_scale, window)?
    let context_t = tensor.transpose(context4, [0, 2, 1, 3])?
    let joined = tensor.reshape(context_t, [1, heads * dim])?
    return Ok(SlideOut(layer: layer, joined: joined))
  }
  let group = heads / kv_heads
  var q_ready = q_row
  var k_ready = k_row
  if theta > 0.0 {
    let q_rot = glimmer.rope(tensor.transpose(q_row, [1, 0, 2])?, theta, offset)?
    q_ready = tensor.transpose(q_rot, [1, 0, 2])?
    let k_rot = glimmer.rope(tensor.transpose(k_row, [1, 0, 2])?, theta, offset)?
    k_ready = tensor.transpose(k_rot, [1, 0, 2])?
  }
  var keys_all = k_ready
  var values_all = v_row
  if let old_keys = old.keys {
    let prior = tensor.transpose(ring_temporal(old_keys, offset, window)?, [1, 0, 2])?
    keys_all = tensor.concatenate([prior, k_ready], 0)?
  }
  if let old_values = old.values {
    let prior = tensor.transpose(ring_temporal(old_values, offset, window)?, [1, 0, 2])?
    values_all = tensor.concatenate([prior, v_row], 0)?
  }
  let len_all = old.length + 1
  let q_h = tensor.transpose(q_ready, [1, 0, 2])?
  let k_h = tensor.transpose(keys_all, [1, 0, 2])?
  let v_h = tensor.transpose(values_all, [1, 0, 2])?
  let mask = chunk_mask(1, len_all, offset, window, false, device)?
  let joined = glimmer.attention_joined(q_h, k_h, v_h, mask, attn_scale, heads, 1, dim, group)?
  let keys_ring = if let existing = old.keys { existing } else { tensor.zeros([kv_heads, window, dim], cfg.dtype, device)? }
  let values_ring = if let existing = old.values { existing } else { tensor.zeros([kv_heads, window, dim], cfg.dtype, device)? }
  let slot = offset % window
  tensor.kv_append(keys_ring, tensor.transpose(k_ready, [1, 0, 2])?, 1, slot)?
  tensor.kv_append(values_ring, tensor.transpose(v_row, [1, 0, 2])?, 1, slot)?
  Ok(SlideOut(layer: LayerCache(keys: keys_ring, values: values_ring, length: stored_len), joined: joined))
}

# Validate the cache shape for consuming `n` tokens at the current offset.
proc check_cache_step(cfg: glimmer.Config, cache: Cache, n: Int) -> Result[Unit, Error] {
  if cache.layers.len() != cfg.num_hidden_layers {
    return Err(error.failure("cache-layers"))
  }
  if cache.offset + n > cfg.max_position_embeddings {
    return Err(error.failure("context-length"))
  }
  let window = cfg.sliding_window
  for li in range(cfg.num_hidden_layers) {
    let layer = cache.layers.get(li)?
    let kind = cfg.layer_types.get(li)?
    var expected = cache.offset
    if kind != "full_attention" and cache.offset > window {
      expected = window
    }
    if layer.length != expected {
      return Err(error.failure("cache-shape"))
    }
    if (layer.keys == null) != (layer.length == 0) {
      return Err(error.failure("cache-shape"))
    }
    if (layer.keys == null) != (layer.values == null) {
      return Err(error.failure("cache-shape"))
    }
    if let keys = layer.keys {
      let shape = tensor.shape(keys)?
      if kind == "full_attention" {
        if shape.len() != 3 or shape.get(0)? != cfg.num_key_value_heads or shape.get(1)? < layer.length
           or shape.get(2)? != cfg.head_dim {
          return Err(error.failure("cache-shape"))
        }
      } else if shape.len() != 3 or shape.get(0)? != cfg.num_key_value_heads or shape.get(1)? != window
                or shape.get(2)? != cfg.head_dim {
        return Err(error.failure("cache-shape"))
      }
    }
  }
  Ok(())
}

# Lazy hidden-state core shared by the host-token chunk path and the device-token step path:
# `embedded` ([n, hidden]) through every layer, the final norm, lm_head and the softcap. The
# returned logits ([n, vocab]) are not evaluated here.
type CoreOut = {cache: Cache, logits: Tensor}

type Attended = {layer: LayerCache, joined: Tensor}

# Append `n` new rows of one lane at `offset` of `old` and return the updated layer cache and
# the attention output [n, heads * dim]: rope, KV-cache update and attention for one lane. The
# full-attention and chunked sliding-window branches work for any n >= 1; sliding n == 1 reuses
# sliding_step. Masks are passed in (built once per forward per lane) for the f32 paths.
proc attend_rows(cfg: glimmer.Config, kind: Str, theta: Float, q_rows: Tensor, k_rows: Tensor,
                 v_rows: Tensor, old: LayerCache, offset: Int, n: Int, device: Str,
                 full_mask: Tensor?, slide_mask: Tensor?) -> Result[Attended, Error] {
  let heads = cfg.num_attention_heads
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  let window = cfg.sliding_window
  let attn_scale = 1.0 / dim.float().sqrt()
  let group = heads / kv_heads
  if kind == "full_attention" {
    # Full-attention KV lives head-first in a preallocated buffer [kv_heads, capacity, dim]:
    # each step appends its rows in place (tensor.kv_append) and sdpa reads the filled prefix
    # as [1, kv_heads, len_all, dim]; no per-step copy of the cache.
    var q_hf = tensor.transpose(q_rows, [1, 0, 2])?
    var k_hf = tensor.transpose(k_rows, [1, 0, 2])?
    if theta > 0.0 {
      q_hf = glimmer.rope(q_hf, theta, offset)?
      k_hf = glimmer.rope(k_hf, theta, offset)?
    }
    let v_hf = tensor.transpose(v_rows, [1, 0, 2])?
    let keys_buf = kv_append_buffer(old.keys, old.length, k_hf, n, kv_heads, dim, cfg.dtype, device)?
    let values_buf = kv_append_buffer(old.values, old.length, v_hf, n, kv_heads, dim, cfg.dtype, device)?
    let len_all = old.length + n
    let k_view = tensor.slice(keys_buf, 1, 0, len_all)?
    let v_view = tensor.slice(values_buf, 1, 0, len_all)?
    let joined = if cfg.dtype == "bf16" {
      full_attention_hf(q_hf, k_view, v_view, n, heads, kv_heads, dim, attn_scale)?
    } else {
      let mask = if let given = full_mask { given } else {
        chunk_mask(n, len_all, offset, window, true, device)?
      }
      glimmer.attention_joined(q_hf, k_view, v_view, mask, attn_scale, heads, n, dim, group)?
    }
    return Ok(Attended(layer: LayerCache(keys: keys_buf, values: values_buf, length: offset + n),
                       joined: joined))
  }
  if n == 1 {
    let slide = sliding_step(cfg, q_rows, k_rows, v_rows, old, offset, theta, device)?
    return Ok(Attended(layer: slide.layer, joined: slide.joined))
  }
  # Chunked prefill (n > 1): the temporal window is the ring's temporal order plus the new rows,
  # and the masked/windowed attention runs over it as before; the new rows then land in the ring
  # in place.
  var q_ready = q_rows
  var k_ready = k_rows
  if theta > 0.0 {
    let q_rot = glimmer.rope(tensor.transpose(q_rows, [1, 0, 2])?, theta, offset)?
    q_ready = tensor.transpose(q_rot, [1, 0, 2])?
    let k_rot = glimmer.rope(tensor.transpose(k_rows, [1, 0, 2])?, theta, offset)?
    k_ready = tensor.transpose(k_rot, [1, 0, 2])?
  }
  var keys_all = k_ready
  var values_all = v_rows
  if let old_keys = old.keys {
    let prior = tensor.transpose(ring_temporal(old_keys, offset, window)?, [1, 0, 2])?
    keys_all = tensor.concatenate([prior, k_ready], 0)?
  }
  if let old_values = old.values {
    let prior = tensor.transpose(ring_temporal(old_values, offset, window)?, [1, 0, 2])?
    values_all = tensor.concatenate([prior, v_rows], 0)?
  }
  let len_all = old.length + n
  let total = offset + n
  let stored_len = if total > window { window } else { total }
  let joined = if cfg.dtype == "bf16" {
    donor_window_attention(q_ready, keys_all, values_all, old.length, n, heads, kv_heads, dim,
      window, attn_scale)?
  } else {
    let q_h = tensor.transpose(q_ready, [1, 0, 2])?
    let k_h = tensor.transpose(keys_all, [1, 0, 2])?
    let v_h = tensor.transpose(values_all, [1, 0, 2])?
    let mask = if let given = slide_mask { given } else {
      chunk_mask(n, len_all, offset, window, false, device)?
    }
    glimmer.attention_joined(q_h, k_h, v_h, mask, attn_scale, heads, n, dim, group)?
  }
  let keys_ring = if let existing = old.keys { existing } else { tensor.zeros([kv_heads, window, dim], cfg.dtype, device)? }
  let values_ring = if let existing = old.values { existing } else { tensor.zeros([kv_heads, window, dim], cfg.dtype, device)? }
  ring_write(keys_ring, tensor.transpose(k_ready, [1, 0, 2])?, n, offset, window)?
  ring_write(values_ring, tensor.transpose(v_rows, [1, 0, 2])?, n, offset, window)?
  Ok(Attended(layer: LayerCache(keys: keys_ring, values: values_ring, length: stored_len),
              joined: joined))
}

proc forward_core(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                  embedded: Tensor, n: Int, cache: Cache, device: Str) -> Result[CoreOut, Error] {
  let hidden_size = cfg.hidden_size
  let heads = cfg.num_attention_heads
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  let window = cfg.sliding_window
  var hidden = glimmer.rms_core(embedded, cfg.rms_norm_eps, device)?
  let ones = tensor.broadcast_to(tensor.from_f32([1], [1.0], device)?, [hidden_size])?
  var full_mask: Tensor? = null
  var slide_mask: Tensor? = null
  if cfg.dtype != "bf16" {
    for li in range(cfg.num_hidden_layers) {
      let layer = cache.layers.get(li)?
      let kind = cfg.layer_types.get(li)?
      if kind == "full_attention" {
        if full_mask == null {
          full_mask = chunk_mask(n, layer.length + n, cache.offset, window, true, device)?
        }
      } else if n > 1 {
        if slide_mask == null {
          slide_mask = chunk_mask(n, layer.length + n, cache.offset, window, false, device)?
        }
      }
    }
  }
  var new_layers: List[LayerCache] = []
  for li in range(cfg.num_hidden_layers) {
    let prefix = f"language_model.model.layers.{li}"
    let input_w = glimmer.must_get(weights, prefix + ".input_layernorm.weight")?
    let normed = glimmer.centered_norm(hidden, input_w, cfg.rms_norm_eps, ones, device)?
    let q_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.q_proj")?
    let k_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.k_proj")?
    let v_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.v_proj")?
    let gate_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.gate_proj")?
    let q3 = glimmer.rms_core(tensor.reshape(q_proj, [n, heads, dim])?, cfg.rms_norm_eps, device)?
    let q_scaled = glimmer.qk_scale(q3, cfg.qk_scale_factor, cfg)?
    let k3 = glimmer.rms_core(tensor.reshape(k_proj, [n, kv_heads, dim])?, cfg.rms_norm_eps, device)?
    let v3 = tensor.reshape(v_proj, [n, kv_heads, dim])?
    let kind = cfg.layer_types.get(li)?
    let theta = glimmer.theta_float(cfg.layer_rope_theta.get(li)?)?
    let old = cache.layers.get(li)?
    let attended = attend_rows(cfg, kind, theta, q_scaled, k3, v3, old, cache.offset, n, device,
                               full_mask, slide_mask)?
    new_layers += [attended.layer]
    let joined = attended.joined
    let sig = tensor.sigmoid(gate_proj)?
    let gated = tensor.mul(joined, sig)?
    let attn = glimmer.linear(gated, weights, quant, prefix + ".self_attn.o_proj")?
    let post_attn_w = glimmer.must_get(weights, prefix + ".post_attention_layernorm.weight")?
    let pre_ff_w = glimmer.must_get(weights, prefix + ".pre_feedforward_layernorm.weight")?
    let prep = tensor.prepare_mlp_input(hidden, attn, post_attn_w, pre_ff_w, ones,
                                        cfg.post_norm_eps, cfg.rms_norm_eps)?
    let residual = prep.get(0)?
    let mlp_in = prep.get(1)?
    let up = glimmer.linear(mlp_in, weights, quant, prefix + ".mlp.up_proj")?
    let gate_mlp = glimmer.linear(mlp_in, weights, quant, prefix + ".mlp.gate_proj")?
    let silu = tensor.mul(gate_mlp, tensor.sigmoid(gate_mlp)?)?
    let swiglu = tensor.mul(silu, up)?
    let down = glimmer.linear(swiglu, weights, quant, prefix + ".mlp.down_proj")?
    let post_ff_w = glimmer.must_get(weights, prefix + ".post_feedforward_layernorm.weight")?
    hidden = tensor.finish_mlp(residual, down, post_ff_w, ones, cfg.post_norm_eps)?
  }
  # Every caller reads only the last position's logits, so slice it before the final norm and
  # lm_head: the [n, vocab] logits and softcap never exist for the other n-1 rows.
  let tail = tensor.slice(hidden, 0, n - 1, n)?
  let final_w = glimmer.must_get(weights, "language_model.model.norm.weight")?
  let final_norm = glimmer.weighted_norm(tail, final_w, cfg.rms_norm_eps, device)?
  let logits_raw = glimmer.linear(final_norm, weights, quant, "language_model.lm_head")?
  let scaled = tensor.scale(logits_raw, cfg.output_multiplier)?
  let shape = tensor.shape(scaled)?
  let cap = glimmer.act_cast(tensor.from_f32([1], [cfg.final_logit_softcapping], device)?, cfg.dtype)?
  let cap_b = tensor.broadcast_to(cap, shape)?
  let reduced = tensor.div(scaled, cap_b)?
  let capped = tensor.tanh(reduced)?
  let logits = tensor.scale(capped, cfg.final_logit_softcapping)?
  Ok(CoreOut(cache: Cache(layers: new_layers, offset: cache.offset + n), logits: logits))
}

# Dequantize the embedding rows of `tokens` into [n, hidden].
proc embed_rows(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                tokens: List[Int]) -> Result[Tensor, Error] {
  let hidden_size = cfg.hidden_size
  let embed_module = "language_model.model.embed_tokens"
  let embed_bits = glimmer.quant_bits(quant, embed_module)?
  let embed_weight = glimmer.must_get(weights, embed_module + ".weight")?
  let embed_scales = glimmer.must_get(weights, embed_module + ".scales")?
  let embed_biases = glimmer.must_get(weights, embed_module + ".biases")?
  var rows: List[Tensor] = []
  for token in tokens {
    if token < 0 or token >= cfg.vocab_size {
      return Err(error.failure("token-range"))
    }
    let pw = tensor.slice(embed_weight, 0, token, token + 1)?
    let ps = tensor.slice(embed_scales, 0, token, token + 1)?
    let pb = tensor.slice(embed_biases, 0, token, token + 1)?
    let deq = tensor.dequantize(pw, ps, pb, embed_bits, quant.group_size, quant.mode)?
    rows += [tensor.reshape(deq, [1, hidden_size])?]
  }
  tensor.concatenate(rows, 0)
}

## Run one token chunk through the graph using and updating the KV cache.
export proc forward_cached(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                           tokens: List[Int], cache: Cache, device: Str) -> Result[Chunk, Error] {
  let n = tokens.len()
  if n == 0 {
    return Err(error.failure("token-empty"))
  }
  check_cache_step(cfg, cache, n)?
  let embedded = embed_rows(cfg, quant, weights, tokens)?
  let core = forward_core(cfg, quant, weights, embedded, n, cache, device)?
  let last32 = glimmer.act_f32(core.logits)?
  let am = tensor.argmax(last32, -1)?
  tensor.eval(am)?
  let argmax = tensor.read_u32(am)?.get(0)?
  tensor.eval(last32)?
  let values = tensor.read_f32(last32)?
  Ok(Chunk(cache: core.cache, logits: values, argmax: argmax))
}

## One device-token decode step: the advanced cache and the lazy last-position outputs
## (u32 argmax [1] and f32 logits row [1, vocab]). Nothing is evaluated here.
export type Step = {cache: Cache, argmax: Tensor, logits: Tensor}

## Build one decode step whose token id is a device tensor: the quantized embedding row is
## gathered with take, so the next token can stay on the device across pipelined steps.
export proc forward_step_device(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                                token: Tensor, cache: Cache, device: Str) -> Result[Step, Error] {
  if tensor.device(token)? != device {
    return Err(error.failure("token-device"))
  }
  let token_shape = tensor.shape(token)?
  if token_shape.len() != 1 or token_shape.get(0)? != 1 {
    return Err(error.failure("token-shape"))
  }
  check_cache_step(cfg, cache, 1)?
  let hidden_size = cfg.hidden_size
  let embed_module = "language_model.model.embed_tokens"
  let embed_bits = glimmer.quant_bits(quant, embed_module)?
  let embed_weight = glimmer.must_get(weights, embed_module + ".weight")?
  let embed_scales = glimmer.must_get(weights, embed_module + ".scales")?
  let embed_biases = glimmer.must_get(weights, embed_module + ".biases")?
  let pw = tensor.take(embed_weight, token, 0)?
  let ps = tensor.take(embed_scales, token, 0)?
  let pb = tensor.take(embed_biases, token, 0)?
  let deq = tensor.dequantize(pw, ps, pb, embed_bits, quant.group_size, quant.mode)?
  let embedded = tensor.reshape(deq, [1, hidden_size])?
  let core = forward_core(cfg, quant, weights, embedded, 1, cache, device)?
  let last32 = glimmer.act_f32(core.logits)?
  let am = tensor.argmax(last32, -1)?
  Ok(Step(cache: core.cache, argmax: am, logits: last32))
}

## Generation options for the stateful loop.
export type GenOptions = {
  max_tokens: Int,
  sampler: Sampler,
  seed: Int,
  stop_tokens: List[Int],
  stop_strings: List[Str],
  stop_reasoning: Bool,
  chunk: Int,
  cancel_after: Int,
  cancel_chunk: Int,
  teacher: List[Int],
}

## One lane's decode state for batch decode.
export type Lane = {cache: Cache, logits: List[Float], argmax: Int = -1}

## Result of a constrained greedy generation.
export type Constrained = {tokens: List[Int], text: Str, reason: Str}

## Full generation state, including what resume needs.
export type Generation = {
  tokens: List[Int],
  text: Str,
  reason: Str,
  cache: Cache,
  logits: List[Float],
  greedy: Int,
  rng: Rng,
  detok: tokenizer.Detok,
  channel: ChannelState,
  committed: Str,
  pending: Str,
  pending_prompt: List[Int],
  chunks_done: Int,
  teacher_pos: Int,
}

## Validate generation and sampling options.
export proc validate_gen_options(options: GenOptions) -> Result[Unit, Error] {
  validate_sampler(options.sampler)?
  if options.seed == 0 {
    return Err(error.failure("sampling-seed"))
  }
  if options.max_tokens < 0 {
    return Err(error.failure("options-max-tokens"))
  }
  if options.chunk < 0 {
    return Err(error.failure("options-chunk"))
  }
  if options.cancel_after < -1 or options.cancel_chunk < -1 {
    return Err(error.failure("options-cancel"))
  }
  Ok(())
}

proc earliest_stop(text: Str, stops: List[Str]) -> Int {
  var best = -1
  var best_len = 0
  for stop in stops {
    if stop == "" {
      continue
    }
    if let index = text.find(stop) {
      let len = stop.byte_len()
      if best < 0 or index < best or (index == best and len > best_len) {
        best = index
        best_len = len
      }
    }
  }
  best
}

proc stop_suffix_len(text: Str, stops: List[Str]) -> Int {
  var longest = 0
  for stop in stops {
    if stop.byte_len() > longest {
      longest = stop.byte_len()
    }
  }
  let n = text.byte_len()
  var max_len = longest - 1
  if max_len > n {
    max_len = n
  }
  var size = max_len
  while size > 0 {
    for stop in stops {
      if stop.byte_len() >= size and bytes_prefix_eq(stop, text, n - size, size) {
        return size
      }
    }
    size -= 1
  }
  0
}

# Emitted-token side effects shared by the serial and pipelined decode loops: append the token,
# advance detokenization and channel splitting, and apply the stop-string and stop-reasoning
# checks. Returns the updated state and a stop reason ("" to continue).
type EmitResult = {st: Generation, reason: Str}

proc emit_token(st: Generation, tok: tokenizer.Tokenizer, token: Int, options: GenOptions) -> Result[EmitResult, Error] {
  var next = st
  next.tokens += [token]
  let step = tokenizer.detok_add(tok, next.detok, token)?
  next.detok = step.detok
  let before_open = next.channel.think_open
  let delta = channel_feed(next.channel, step.text)?
  next.channel = delta.state
  next.pending += delta.visible
  let stop_at = earliest_stop(next.pending, options.stop_strings)
  if stop_at >= 0 {
    next.committed += next.pending.byte_slice(0, stop_at)
    next.pending = ""
    return Ok(EmitResult(st: next, reason: "stop-string"))
  }
  let keep = stop_suffix_len(next.pending, options.stop_strings)
  let pending_len = next.pending.byte_len()
  if pending_len > keep {
    next.committed += next.pending.byte_slice(0, pending_len - keep)
    next.pending = next.pending.byte_slice(pending_len - keep, keep)
  }
  if options.stop_reasoning and before_open and !next.channel.think_open {
    return Ok(EmitResult(st: next, reason: "reasoning-stop"))
  }
  Ok(EmitResult(st: next, reason: ""))
}

# Fill the host decode state after consuming one token from a built step: wait only for the
# step's own outputs, read the argmax and f32 logits row, and adopt its cache.
proc settle_step(st: Generation, step: Step) -> Result[Generation, Error] {
  var out = st
  out.cache = step.cache
  tensor.wait(step.logits)?
  out.logits = tensor.read_f32(step.logits)?
  tensor.wait(step.argmax)?
  out.greedy = tensor.read_u32(step.argmax)?.get(0)?
  Ok(out)
}

## Pipelined greedy decode: step i+1's graph is built from step i's device argmax and scheduled
## with tensor.async_eval before waiting for step i's argmax, so the ~15 ms host graph build
## overlaps the ~68 ms GPU step; the next token stays a device array (take on the quantized
## embedding) and is read to the host only for output and stop-token checks. Preconditions match
## the serial loop exactly; host logits are materialized only when a step settles the state.
export proc decode_pipelined(tok: tokenizer.Tokenizer, cfg: glimmer.Config, quant: glimmer.Quant,
                             weights: Map[Str, Tensor], st_in: Generation, options: GenOptions,
                             device: Str) -> Result[Generation, Error] {
  var st = st_in
  if options.cancel_after >= 0 and st.tokens.len() >= options.cancel_after {
    st.reason = "cancelled"
    return Ok(st)
  }
  if st.tokens.len() >= options.max_tokens {
    st.reason = "max-tokens"
    return Ok(st)
  }
  var token = st.greedy
  if token in options.stop_tokens {
    st.reason = "stop-token"
    return Ok(st)
  }
  if token < 0 or token >= cfg.vocab_size {
    return Err(error.failure("token-range"))
  }
  let first = tensor.from_u32([1], [token], device)?
  var pending = forward_step_device(cfg, quant, weights, first, st.cache, device)?
  tensor.async_eval([pending.logits, pending.argmax])?
  while st.reason == "" {
    let emitted = emit_token(st, tok, token, options)?
    st = emitted.st
    var stop_reason = emitted.reason
    if stop_reason == "" {
      if options.cancel_after >= 0 and st.tokens.len() >= options.cancel_after {
        stop_reason = "cancelled"
      } else if st.tokens.len() >= options.max_tokens {
        stop_reason = "max-tokens"
      }
    }
    if stop_reason != "" {
      st = settle_step(st, pending)?
      tensor.close(pending.logits)?
      tensor.close(pending.argmax)?
      st.reason = stop_reason
      break
    }
    # Commit this step: adopt its cache and retire the previous step's unique KV handles.
    let prior_cache = st.cache
    st.cache = pending.cache
    cache_retire(prior_cache, pending.cache)?
    # Schedule the next step from this step's device argmax while it is still in flight, then
    # wait only for this step's own argmax to read the next token.
    let next_step = forward_step_device(cfg, quant, weights, pending.argmax, pending.cache, device)?
    tensor.async_eval([next_step.logits, next_step.argmax])?
    tensor.wait(pending.argmax)?
    let next_token = tensor.read_u32(pending.argmax)?.get(0)?
    if next_token in options.stop_tokens {
      st = settle_step(st, pending)?
      tensor.close(pending.logits)?
      tensor.close(pending.argmax)?
      tensor.close(next_step.logits)?
      tensor.close(next_step.argmax)?
      st.reason = "stop-token"
      break
    }
    if next_token < 0 or next_token >= cfg.vocab_size {
      return Err(error.failure("token-range"))
    }
    tensor.close(pending.logits)?
    tensor.close(pending.argmax)?
    st.greedy = next_token
    token = next_token
    pending = next_step
  }
  Ok(st)
}

proc run_generation(tok: tokenizer.Tokenizer, cfg: glimmer.Config, quant: glimmer.Quant,
                    weights: Map[Str, Tensor], start: Generation, options: GenOptions,
                    device: Str) -> Result[Generation, Error] {
  var st = Generation(tokens: start.tokens, text: "", reason: "", cache: start.cache,
                      logits: start.logits, greedy: start.greedy, rng: start.rng, detok: start.detok,
                      channel: start.channel, committed: start.committed, pending: start.pending,
                      pending_prompt: start.pending_prompt, chunks_done: start.chunks_done,
                      teacher_pos: start.teacher_pos)
  while st.pending_prompt.len() > 0 and st.reason == "" {
    if options.cancel_chunk >= 0 and st.chunks_done >= options.cancel_chunk {
      st.reason = "cancelled"
      break
    }
    let remaining = st.pending_prompt.len()
    var n = remaining
    if options.chunk > 0 and options.chunk < remaining {
      n = options.chunk
    }
    let piece = st.pending_prompt[0..n]
    let chunk = forward_cached(cfg, quant, weights, piece, st.cache, device)?
    st.cache = chunk.cache
    st.logits = chunk.logits
    st.greedy = chunk.argmax
    st.pending_prompt = st.pending_prompt[n..remaining]
    st.chunks_done += 1
  }
  if st.reason == "" and options.teacher.len() == 0 and options.sampler.temperature == 0.0 and st.greedy >= 0 and st.logits.len() > 0 {
    st = decode_pipelined(tok, cfg, quant, weights, st, options, device)?
  }
  while st.reason == "" {
    if options.cancel_after >= 0 and st.tokens.len() >= options.cancel_after {
      st.reason = "cancelled"
      break
    }
    if st.tokens.len() >= options.max_tokens {
      st.reason = "max-tokens"
      break
    }
    if st.logits.len() == 0 {
      st.reason = "cancelled"
      break
    }
    var token = 0
    if st.teacher_pos < options.teacher.len() {
      token = options.teacher.get(st.teacher_pos)?
      st.teacher_pos += 1
    } else {
      let picked = if options.sampler.temperature == 0.0 and st.greedy >= 0 {
        sample_greedy(options.sampler, st.rng, st.greedy)?
      } else {
        sample(st.logits, options.sampler, st.rng)?
      }
      token = picked.token
      st.rng = picked.rng
    }
    if token in options.stop_tokens {
      st.reason = "stop-token"
      break
    }
    if token < 0 or token >= cfg.vocab_size {
      return Err(error.failure("token-range"))
    }
    let chunk = forward_cached(cfg, quant, weights, [token], st.cache, device)?
    st.cache = chunk.cache
    st.logits = chunk.logits
    st.greedy = chunk.argmax
    let emitted = emit_token(st, tok, token, options)?
    st = emitted.st
    if emitted.reason != "" {
      st.reason = emitted.reason
      break
    }
  }
  var text = st.committed
  if st.reason == "stop-string" {
    text = st.committed
  } else if st.reason == "cancelled" {
    text = st.committed + st.pending
  } else {
    let done = channel_finish(st.channel)?
    st.channel = done.state
    text = st.committed + st.pending + done.visible
    st.pending = ""
  }
  st.text = text
  Ok(st)
}

## Prefill the prompt and decode tokens until a stop reason or cancellation.
export proc generate(tok: tokenizer.Tokenizer, cfg: glimmer.Config, quant: glimmer.Quant,
                     weights: Map[Str, Tensor], prompt: List[Int], options: GenOptions,
                     device: Str) -> Result[Generation, Error] {
  validate_gen_options(options)?
  if prompt.len() == 0 {
    return Err(error.failure("prompt-empty"))
  }
  if prompt.len() > cfg.max_position_embeddings {
    return Err(error.failure("context-length"))
  }
  let start = Generation(tokens: [], text: "", reason: "", cache: cache_empty(cfg), logits: [],
                         greedy: -1, rng: Rng(state: options.seed), detok: tokenizer.Detok(first: true),
                         channel: channel_new(), committed: "", pending: "",
                         pending_prompt: prompt, chunks_done: 0, teacher_pos: 0)
  run_generation(tok, cfg, quant, weights, start, options, device)
}

## Resume a cancelled generation from its retained state.
export proc resume(tok: tokenizer.Tokenizer, cfg: glimmer.Config, quant: glimmer.Quant,
                   weights: Map[Str, Tensor], from: Generation, options: GenOptions,
                   device: Str) -> Result[Generation, Error] {
  validate_gen_options(options)?
  run_generation(tok, cfg, quant, weights, from, options, device)
}

# One lane's rows in a mixed forward: its cache before the forward and the 1..chunk tokens
# appended at its offset; row0 is its first row in the stacked [N, hidden] batch.
type LanePlan = {cache: Cache, rows: List[Int], row0: Int, full_mask: Tensor?, slide_mask: Tensor?}

## Run the rows of several lanes through one forward: every lane's rows are stacked into one
## [N, hidden] batch so each quantized weight read (norm, projections, MLP, lm_head) serves all
## lanes and both kinds of work (prefill chunks and decode tokens); RoPE, the KV-cache update
## and attention stay per lane because each lane has its own cache and position. With
## `need_logits` false only each lane's last-row argmax is read back (one device eval and nb
## ints); true also materializes the last row's logits on the host.
export proc forward_lanes(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                          caches: List[Cache], rows: List[List[Int]], device: Str,
                          need_logits: Bool) -> Result[List[Lane], Error] {
  let nb = caches.len()
  if nb != rows.len() {
    return Err(error.failure("batch-length"))
  }
  if nb == 0 {
    return Ok([])
  }
  if nb == 1 {
    let cache = caches.get(0)?
    let row = rows.get(0)?
    if row.len() == 0 {
      return Err(error.failure("token-empty"))
    }
    if row.len() > 1 or need_logits {
      let chunk = forward_cached(cfg, quant, weights, row, cache, device)?
      return Ok([Lane(cache: chunk.cache, logits: chunk.logits, argmax: chunk.argmax)])
    }
    check_cache_step(cfg, cache, 1)?
    let token = row.get(0)?
    if token < 0 or token >= cfg.vocab_size {
      return Err(error.failure("token-range"))
    }
    let embedded = embed_rows(cfg, quant, weights, [token])?
    let core = forward_core(cfg, quant, weights, embedded, 1, cache, device)?
    let am = tensor.argmax(glimmer.act_f32(core.logits)?, -1)?
    tensor.eval(am)?
    let pick = tensor.read_u32(am)?.get(0)?
    return Ok([Lane(cache: core.cache, logits: [], argmax: pick)])
  }
  let hidden_size = cfg.hidden_size
  let heads = cfg.num_attention_heads
  let kv_heads = cfg.num_key_value_heads
  let dim = cfg.head_dim
  let window = cfg.sliding_window
  var plans: List[LanePlan] = []
  var total = 0
  for bi in range(nb) {
    let cache = caches.get(bi)?
    let row = rows.get(bi)?
    let n_l = row.len()
    if n_l < 1 {
      return Err(error.failure("token-empty"))
    }
    check_cache_step(cfg, cache, n_l)?
    for token in row {
      if token < 0 or token >= cfg.vocab_size {
        return Err(error.failure("token-range"))
      }
    }
    var full_mask: Tensor? = null
    var slide_mask: Tensor? = null
    if cfg.dtype != "bf16" {
      for li in range(cfg.num_hidden_layers) {
        let layer = cache.layers.get(li)?
        let kind = cfg.layer_types.get(li)?
        if kind == "full_attention" {
          if full_mask == null {
            full_mask = chunk_mask(n_l, layer.length + n_l, cache.offset, window, true, device)?
          }
        } else if n_l > 1 {
          if slide_mask == null {
            slide_mask = chunk_mask(n_l, layer.length + n_l, cache.offset, window, false, device)?
          }
        }
      }
    }
    plans += [LanePlan(cache: cache, rows: row, row0: total, full_mask: full_mask, slide_mask: slide_mask)]
    total += n_l
  }
  var all_tokens: List[Int] = []
  for plan in plans {
    for token in plan.rows {
      all_tokens += [token]
    }
  }
  let embedded = embed_rows(cfg, quant, weights, all_tokens)?
  var hidden = glimmer.rms_core(embedded, cfg.rms_norm_eps, device)?
  let ones = tensor.broadcast_to(tensor.from_f32([1], [1.0], device)?, [hidden_size])?
  var lane_layers: List[List[LayerCache]] = []
  for bi in range(nb) {
    let none: List[LayerCache] = []
    lane_layers += [none]
  }
  for li in range(cfg.num_hidden_layers) {
    let prefix = f"language_model.model.layers.{li}"
    let input_w = glimmer.must_get(weights, prefix + ".input_layernorm.weight")?
    let normed = glimmer.centered_norm(hidden, input_w, cfg.rms_norm_eps, ones, device)?
    let q_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.q_proj")?
    let k_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.k_proj")?
    let v_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.v_proj")?
    let gate_proj = glimmer.linear(normed, weights, quant, prefix + ".self_attn.gate_proj")?
    let q3 = glimmer.rms_core(tensor.reshape(q_proj, [total, heads, dim])?, cfg.rms_norm_eps, device)?
    let q_scaled = glimmer.qk_scale(q3, cfg.qk_scale_factor, cfg)?
    let k3 = glimmer.rms_core(tensor.reshape(k_proj, [total, kv_heads, dim])?, cfg.rms_norm_eps, device)?
    let v3 = tensor.reshape(v_proj, [total, kv_heads, dim])?
    let kind = cfg.layer_types.get(li)?
    let theta = glimmer.theta_float(cfg.layer_rope_theta.get(li)?)?
    var joined_rows: List[Tensor] = []
    var lli = 0
    for plan in plans {
      let n_l = plan.rows.len()
      let r0 = plan.row0
      let q_l = tensor.slice(q_scaled, 0, r0, r0 + n_l)?
      let k_l = tensor.slice(k3, 0, r0, r0 + n_l)?
      let v_l = tensor.slice(v3, 0, r0, r0 + n_l)?
      let old = plan.cache.layers.get(li)?
      let attended = attend_rows(cfg, kind, theta, q_l, k_l, v_l, old, plan.cache.offset, n_l,
                                 device, plan.full_mask, plan.slide_mask)?
      let prior = lane_layers.get(lli)?
      lane_layers = lane_layers[0..lli] + [prior + [attended.layer]] + lane_layers[lli + 1..nb]
      joined_rows += [attended.joined]
      lli += 1
    }
    let joined_all = tensor.concatenate(joined_rows, 0)?
    let sig = tensor.sigmoid(gate_proj)?
    let gated = tensor.mul(joined_all, sig)?
    let attn = glimmer.linear(gated, weights, quant, prefix + ".self_attn.o_proj")?
    let post_attn_w = glimmer.must_get(weights, prefix + ".post_attention_layernorm.weight")?
    let pre_ff_w = glimmer.must_get(weights, prefix + ".pre_feedforward_layernorm.weight")?
    let prep = tensor.prepare_mlp_input(hidden, attn, post_attn_w, pre_ff_w, ones,
                                        cfg.post_norm_eps, cfg.rms_norm_eps)?
    let residual = prep.get(0)?
    let mlp_in = prep.get(1)?
    let up = glimmer.linear(mlp_in, weights, quant, prefix + ".mlp.up_proj")?
    let gate_mlp = glimmer.linear(mlp_in, weights, quant, prefix + ".mlp.gate_proj")?
    let silu = tensor.mul(gate_mlp, tensor.sigmoid(gate_mlp)?)?
    let swiglu = tensor.mul(silu, up)?
    let down = glimmer.linear(swiglu, weights, quant, prefix + ".mlp.down_proj")?
    let post_ff_w = glimmer.must_get(weights, prefix + ".post_feedforward_layernorm.weight")?
    hidden = tensor.finish_mlp(residual, down, post_ff_w, ones, cfg.post_norm_eps)?
  }
  # Only each lane's last row is sampled: gather those nb rows on the device before the final
  # norm and lm_head so the vocab-sized logits and softcap are built for nb rows, not for all
  # of the tick's prefill chunk rows.
  var last_rows: List[Int] = []
  for plan in plans {
    last_rows += [plan.row0 + plan.rows.len() - 1]
  }
  let sel_t = tensor.from_u32([nb], last_rows, device)?
  let tail = tensor.take(hidden, sel_t, 0)?
  let final_w = glimmer.must_get(weights, "language_model.model.norm.weight")?
  let final_norm = glimmer.weighted_norm(tail, final_w, cfg.rms_norm_eps, device)?
  let logits_raw = glimmer.linear(final_norm, weights, quant, "language_model.lm_head")?
  let scaled = tensor.scale(logits_raw, cfg.output_multiplier)?
  let shape = tensor.shape(scaled)?
  let cap = glimmer.act_cast(tensor.from_f32([1], [cfg.final_logit_softcapping], device)?, cfg.dtype)?
  let cap_b = tensor.broadcast_to(cap, shape)?
  let reduced = tensor.div(scaled, cap_b)?
  let capped = tensor.tanh(reduced)?
  let logits = tensor.scale(capped, cfg.final_logit_softcapping)?
  var out: List[Lane] = []
  if need_logits {
    for bi in range(nb) {
      let plan = plans.get(bi)?
      let row = tensor.slice(logits, 0, bi, bi + 1)?
      let row32 = glimmer.act_f32(row)?
      let am = tensor.argmax(row32, -1)?
      tensor.eval(am)?
      let argmax = tensor.read_u32(am)?.get(0)?
      tensor.eval(row32)?
      let values = tensor.read_f32(row32)?
      let layers = lane_layers.get(bi)?
      out += [Lane(cache: Cache(layers: layers, offset: plan.cache.offset + plan.rows.len()),
                   logits: values, argmax: argmax)]
    }
  } else {
    let logits32 = glimmer.act_f32(logits)?
    let am = tensor.argmax(logits32, -1)?
    tensor.eval(am)?
    let picks = tensor.read_u32(am)?
    for bi in range(nb) {
      let plan = plans.get(bi)?
      let layers = lane_layers.get(bi)?
      out += [Lane(cache: Cache(layers: layers, offset: plan.cache.offset + plan.rows.len()),
                   logits: [], argmax: picks.get(bi)?)]
    }
  }
  Ok(out)
}

## Decode one token in every lane cache, materializing each lane's logits row on the host.
export proc decode_batch(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                         lanes: List[Lane], tokens: List[Int], device: Str) -> Result[List[Lane], Error] {
  if lanes.len() != tokens.len() {
    return Err(error.failure("batch-length"))
  }
  var caches: List[Cache] = []
  var rows: List[List[Int]] = []
  for bi in range(lanes.len()) {
    let lane = lanes.get(bi)?
    caches += [lane.cache]
    rows += [[tokens.get(bi)?]]
  }
  forward_lanes(cfg, quant, weights, caches, rows, device, true)
}

## Decode one token in every lane cache for greedy sampling: the same batched forward, but only
## the per-lane argmax is read back (no host logits rows).
export proc decode_batch_greedy(cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                                lanes: List[Lane], tokens: List[Int], device: Str) -> Result[List[Lane], Error] {
  if lanes.len() != tokens.len() {
    return Err(error.failure("batch-length"))
  }
  var caches: List[Cache] = []
  var rows: List[List[Int]] = []
  for bi in range(lanes.len()) {
    let lane = lanes.get(bi)?
    caches += [lane.cache]
    rows += [[tokens.get(bi)?]]
  }
  forward_lanes(cfg, quant, weights, caches, rows, device, false)
}

## Grammar state for the frozen compact JSON schema automaton.
export type GrammarState = {
  mode: Str,
  mask: Int,
  key: Str,
  count: Int,
  lit: Str,
  lit_pos: Int,
  kind: Str,
  items: Int,
}

pure gstate(mode: Str, mask: Int, key: Str, count: Int, lit: Str, lit_pos: Int, kind: Str, items: Int) -> GrammarState {
  GrammarState(mode: mode, mask: mask, key: key, count: count, lit: lit, lit_pos: lit_pos,
               kind: kind, items: items)
}

## Fresh grammar state before any character.
export proc grammar_start() -> GrammarState {
  gstate("start", 0, "", 0, "", 0, "", 0)
}

pure byte_of_char(ch: Str) -> Int {
  ch.byte_at(0) ?? -1
}

pure is_lower_byte(value: Int) -> Bool {
  value >= 97 and value <= 122
}

pure is_digit_byte(value: Int) -> Bool {
  value >= 48 and value <= 57
}

pure key_prefix_ok(prefix: Str, mask: Int) -> Bool {
  var found = false
  for name in ["name", "score", "count", "ok", "note", "tags"] {
    if name.starts_with(prefix) and mask.bit_and(schema_bit(name)) == 0 {
      found = true
    }
  }
  found
}

pure schema_bit(key: Str) -> Int {
  if key == "name" {
    1
  } else if key == "score" {
    2
  } else if key == "count" {
    4
  } else if key == "ok" {
    8
  } else if key == "note" {
    16
  } else if key == "tags" {
    32
  } else {
    0
  }
}

pure schema_kind(key: Str) -> Str {
  if key == "name" {
    "name"
  } else if key == "score" {
    "score"
  } else if key == "count" {
    "count"
  } else if key == "ok" {
    "ok"
  } else if key == "note" {
    "note"
  } else if key == "tags" {
    "tags"
  } else {
    ""
  }
}

pure grammar_dead(state: GrammarState) -> GrammarState {
  gstate("dead", state.mask, state.key, 0, "", 0, state.kind, state.items)
}

pure grammar_after_char(state: GrammarState, ch: Str) -> GrammarState {
  if ch == "," {
    if state.mask == 63 {
      return grammar_dead(state)
    }
    gstate("obj_next", state.mask, "", 0, "", 0, "", 0)
  } else if ch == "}" {
    if state.mask == 63 {
      gstate("done", state.mask, "", 0, "", 0, "", 0)
    } else {
      grammar_dead(state)
    }
  } else {
    grammar_dead(state)
  }
}

pure grammar_char(state: GrammarState, ch: Str) -> GrammarState {
  let mode = state.mode
  let mask = state.mask
  let key = state.key
  let count = state.count
  let lit = state.lit
  let lit_pos = state.lit_pos
  let kind = state.kind
  let items = state.items
  let b = byte_of_char(ch)
  if mode == "dead" or mode == "done" {
    return grammar_dead(state)
  }
  if mode == "start" {
    if ch == "{" {
      return gstate("obj_first", 0, "", 0, "", 0, "", 0)
    }
    return grammar_dead(state)
  }
  if mode == "obj_first" or mode == "obj_next" {
    if ch == "}" and mode == "obj_first" and mask == 63 {
      return gstate("done", mask, "", 0, "", 0, "", 0)
    }
    if ch == "\"" {
      return gstate("key_chars", mask, "", 0, "", 0, "", 0)
    }
    return grammar_dead(state)
  }
  if mode == "key_chars" {
    if is_lower_byte(b) {
      if count >= 6 {
        return grammar_dead(state)
      }
      if !key_prefix_ok(key + ch, mask) {
        return grammar_dead(state)
      }
      return gstate("key_chars", mask, key + ch, count + 1, "", 0, "", 0)
    }
    if ch == "\"" {
      if count == 0 {
        return grammar_dead(state)
      }
      let bit = schema_bit(key)
      if bit == 0 or mask.bit_and(bit) != 0 {
        return grammar_dead(state)
      }
      return gstate("colon", mask.bit_or(bit), key, 0, "", 0, schema_kind(key), 0)
    }
    return grammar_dead(state)
  }
  if mode == "colon" {
    if ch == ":" {
      return gstate("value_open", mask, key, 0, "", 0, kind, 0)
    }
    return grammar_dead(state)
  }
  if mode == "value_open" {
    if kind == "name" {
      if ch == "\"" {
        return gstate("str", mask, key, 0, "", 0, kind, 0)
      }
      return grammar_dead(state)
    }
    if kind == "score" or kind == "count" {
      if ch == "-" {
        return gstate("num_sign", mask, key, 0, "", 0, kind, 0)
      }
      if is_digit_byte(b) {
        return gstate("num_int", mask, key, 1, "", 0, kind, 0)
      }
      return grammar_dead(state)
    }
    if kind == "ok" {
      if ch == "t" {
        return gstate("lit", mask, key, 0, "true", 1, kind, 0)
      }
      if ch == "f" {
        return gstate("lit", mask, key, 0, "false", 1, kind, 0)
      }
      return grammar_dead(state)
    }
    if kind == "note" {
      if ch == "n" {
        return gstate("lit", mask, key, 0, "null", 1, kind, 0)
      }
      return grammar_dead(state)
    }
    if kind == "tags" {
      if ch == "[" {
        return gstate("arr_start", mask, key, 0, "", 0, kind, 0)
      }
      return grammar_dead(state)
    }
    return grammar_dead(state)
  }
  if mode == "lit" {
    if lit_pos >= lit.byte_len() {
      return grammar_dead(state)
    }
    if lit.byte_slice(lit_pos, 1) == ch {
      let next_pos = lit_pos + 1
      if next_pos == lit.byte_len() {
        return gstate("after_value", mask, "", 0, "", 0, "", 0)
      }
      return gstate("lit", mask, key, 0, lit, next_pos, kind, 0)
    }
    return grammar_dead(state)
  }
  if mode == "str" {
    if is_lower_byte(b) {
      if count >= 4 {
        return grammar_dead(state)
      }
      return gstate("str", mask, key, count + 1, "", 0, kind, 0)
    }
    if ch == "\"" {
      if count == 0 {
        return grammar_dead(state)
      }
      return gstate("after_value", mask, "", 0, "", 0, "", 0)
    }
    return grammar_dead(state)
  }
  if mode == "num_sign" {
    if is_digit_byte(b) {
      return gstate("num_int", mask, key, 1, "", 0, kind, 0)
    }
    return grammar_dead(state)
  }
  if mode == "num_int" {
    if is_digit_byte(b) {
      var max_int = 3
      if kind == "score" {
        max_int = 2
      }
      if count >= max_int {
        return grammar_dead(state)
      }
      return gstate("num_int", mask, key, count + 1, "", 0, kind, 0)
    }
    if ch == "." and kind == "score" {
      return gstate("num_dot", mask, key, 0, "", 0, kind, 0)
    }
    if ch == "," or ch == "}" {
      return grammar_after_char(state, ch)
    }
    return grammar_dead(state)
  }
  if mode == "num_dot" {
    if is_digit_byte(b) {
      return gstate("num_frac", mask, key, 1, "", 0, kind, 0)
    }
    return grammar_dead(state)
  }
  if mode == "num_frac" {
    if is_digit_byte(b) {
      if count >= 2 {
        return grammar_dead(state)
      }
      return gstate("num_frac", mask, key, count + 1, "", 0, kind, 0)
    }
    if ch == "," or ch == "}" {
      return grammar_after_char(state, ch)
    }
    return grammar_dead(state)
  }
  if mode == "arr_start" {
    if ch == "]" {
      return gstate("after_value", mask, "", 0, "", 0, "", 0)
    }
    if ch == "\"" {
      return gstate("arr_str", mask, key, 0, "", 0, kind, 0)
    }
    return grammar_dead(state)
  }
  if mode == "arr_str" {
    if is_lower_byte(b) {
      if count >= 4 {
        return grammar_dead(state)
      }
      return gstate("arr_str", mask, key, count + 1, "", 0, kind, items)
    }
    if ch == "\"" {
      if count == 0 {
        return grammar_dead(state)
      }
      let next_items = items + 1
      if next_items >= 2 {
        return gstate("arr_close", mask, key, 0, "", 0, kind, next_items)
      }
      return gstate("arr_after", mask, key, 0, "", 0, kind, next_items)
    }
    return grammar_dead(state)
  }
  if mode == "arr_after" {
    if ch == "," {
      return gstate("arr_next", mask, key, 0, "", 0, kind, items)
    }
    if ch == "]" {
      return gstate("after_value", mask, "", 0, "", 0, "", 0)
    }
    return grammar_dead(state)
  }
  if mode == "arr_next" {
    if ch == "\"" {
      return gstate("arr_str", mask, key, 0, "", 0, kind, items)
    }
    return grammar_dead(state)
  }
  if mode == "arr_close" {
    if ch == "]" {
      return gstate("after_value", mask, "", 0, "", 0, "", 0)
    }
    return grammar_dead(state)
  }
  if mode == "after_value" {
    return grammar_after_char(state, ch)
  }
  grammar_dead(state)
}

## Advance the grammar state over text.
export proc grammar_step(state: GrammarState, text: Str) -> GrammarState {
  var current = state
  for ch in text {
    current = grammar_char(current, ch)
  }
  current
}

## Allowed token ids at a grammar state; EOS only when the document is complete.
export proc grammar_allowed(tok: tokenizer.Tokenizer, state: GrammarState, eos: Int) -> List[Int] {
  var allowed: List[Int] = []
  if state.mode == "dead" {
    return allowed
  }
  if state.mode == "done" {
    return [eos]
  }
  for id in tok.by_id.keys() {
    if tokenizer.is_special(tok, id) {
      continue
    }
    let text = tok.by_id.get(id)?
    let next = grammar_step(state, text)
    if next.mode != "dead" {
      allowed += [id]
    }
  }
  allowed
}

## Grammar-constrained greedy generation until EOS or max steps.
export proc constrained_greedy(tok: tokenizer.Tokenizer, cfg: glimmer.Config, quant: glimmer.Quant,
                               weights: Map[Str, Tensor], prompt: List[Int], max_steps: Int,
                               eos: Int, device: Str) -> Result[Constrained, Error] {
  if prompt.len() == 0 {
    return Err(error.failure("prompt-empty"))
  }
  if max_steps < 2 {
    return Err(error.failure("grammar-steps"))
  }
  var cache = cache_empty(cfg)
  let prefill = forward_cached(cfg, quant, weights, prompt, cache, device)?
  cache = prefill.cache
  var logits = prefill.logits
  var state = grammar_start()
  var tokens: List[Int] = []
  var reason = "max-steps"
  var step = 0
  while step < max_steps {
    let allowed = grammar_allowed(tok, state, eos)
    if allowed.len() == 0 {
      return Err(error.failure("grammar-no-token"))
    }
    let masked = grammar_apply(logits, allowed)
    let pick = argmax_index(masked)?
    if pick == eos {
      reason = "eos"
      break
    }
    let chunk = forward_cached(cfg, quant, weights, [pick], cache, device)?
    cache = chunk.cache
    logits = chunk.logits
    tokens += [pick]
    state = grammar_step(state, tokenizer.segment(tok, pick)?)
    step += 1
  }
  let text = tokenizer.decode(tok, tokens)?
  Ok(Constrained(tokens: tokens, text: text, reason: reason))
}
