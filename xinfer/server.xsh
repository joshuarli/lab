##! FX-facing inference request state machine, continuous batching and streaming contract.

use admission
use memory
use generation
use tokenizer
use glimmer
use glimmer_template
use wire_json

## A parsed chat completion request with frozen defaults.
export type ChatRequest = {
  model: Str,
  messages: List[generation.Message],
  stream: Bool,
  max_tokens: Int,
  temperature: Float,
  top_p: Float,
  top_k: Int,
  seed: Int,
  stop: List[Str],
  reasoning_effort: Str,
  preserve_thinking: Bool,
  enable_thinking: Bool,
  tools: List[generation.ToolDef],
  real_messages: List[glimmer_template.Message]? = null,
  real_tools: List[glimmer_template.Tool]? = null,
  response_format: Str? = null,
  current_date: Str? = null,
}

type RawRequest = {
  model: Str?,
  messages: List[generation.Message]?,
  stream: Bool?,
  max_tokens: Int?,
  temperature: Float?,
  top_p: Float?,
  top_k: Int?,
  seed: Int?,
  stop: List[Str]?,
  reasoning_effort: Str?,
  preserve_thinking: Bool?,
  enable_thinking: Bool?,
  tools: List[generation.ToolDef]?,
}

type WirePart = {type: Str? = null, text: Str? = null}

type WireFunction = {
  name: Str? = null,
  description: Str? = null,
  parameters: Any? = null,
  defer_loading: Bool? = null,
  arguments: Str? = null,
}

type WireToolCall = {
  id: Str? = null,
  type: Str? = null,
  function: WireFunction? = null,
  name: Str? = null,
  arguments: Any? = null,
}

type WireMessage = {
  role: Str,
  content: Union[Str, List[WirePart]]? = null,
  reasoning_content: Str? = null,
  reasoning: Str? = null,
  recipient: Str? = null,
  end_turn: Bool? = null,
  tool_calls: List[WireToolCall]? = null,
  name: Str? = null,
  tool_call_id: Str? = null,
  render_timestamp: Bool? = null,
  timestamp: Str? = null,
}

type WireToolMember = {
  name: Str?,
  description: Str?,
  parameters: Any?,
  defer_loading: Bool?,
  function: WireFunction?,
}

type WireTool = {
  type: Str?,
  name: Str?,
  description: Str?,
  parameters: Any?,
  defer_loading: Bool?,
  tools: List[WireToolMember]?,
  function: WireFunction?,
}

type WireTemplateKwargs = {enable_thinking: Bool?, preserve_thinking: Bool?, reasoning_effort: Str?}

type WireRequest = {
  model: Str?,
  messages: List[WireMessage]?,
  stream: Bool?,
  max_tokens: Int?,
  temperature: Union[Int, Float]?,
  top_p: Union[Int, Float]?,
  top_k: Int?,
  seed: Int?,
  stop: List[Str]?,
  reasoning_effort: Str?,
  preserve_thinking: Bool?,
  enable_thinking: Bool?,
  tools: List[WireTool]?,
  chat_template_kwargs: WireTemplateKwargs?,
  response_format: Any?,
}

## One outbound frame for a request: an SSE frame or a non-stream JSON document.
export type OutEvent = {id: Str, stream: Bool, frame: Str, final: Bool}

## One reasoning/content delta produced by the think splitter.
export type ThinkDelta = {kind: Str, text: Str}

## Think splitter state over the visible stream.
export type ThinkState = {open: Bool, pending: Str}

## Think splitter step result.
export type ThinkFeed = {state: ThinkState, deltas: List[ThinkDelta]}

## One tool call function name and JSON argument text.
export type ToolFunction = {name: Str, arguments: Str}

## One tool call in a completion document.
export type ToolCallOut = {id: Str, type: Str, function: ToolFunction}

## One tool call delta inside an SSE chunk.
export type ToolCallDelta = {index: Int, id: Str, type: Str, function: ToolFunction}

## Per-request live slot state.
export type Slot = {
  request: ChatRequest,
  prompt_len: Int,
  gen: generation.Generation,
  role_sent: Bool,
  sent: Str,
  think: ThinkState,
  raw_text: Str,
  step: Int,
  closed: Bool,
  finish_reason: Str,
  completion_tokens: Int,
  prefill_tokens: Int = 0,
  dev_step: generation.Step? = null,
}

## The server state: admission queues, slots, outbox and counters.
export type Server = {
  model: Str,
  tok: tokenizer.Tokenizer,
  mode: Str,
  device: Str,
  cfg: glimmer.Config,
  quant: glimmer.Quant,
  weights: Map[Str, Tensor],
  fake_logits: Map[Str, List[List[Float]]],
  chunk: Int,
  eos: List[Int],
  admit: admission.State,
  requests: Map[Str, Slot],
  outbox: List[OutEvent],
  completed: Int,
  aborted: Int,
  failed: Int,
  generated: Int,
  real: Bool = false,
  today: Str = "",
  ctx_ceiling: Int = 131072,
  reply_ceiling: Int = 16384,
  pending_retire: List[generation.Step] = [],
}

## Parsed server events.
export type Events = {server: Server, events: List[OutEvent]}

type RoleDelta = {role: Str}
type ContentDelta = {content: Str}
type ReasoningDelta = {reasoning_content: Str}
type ToolDelta = {tool_calls: List[ToolCallDelta]}
type RoleChoice = {index: Int, delta: RoleDelta, finish_reason: Str?}
type ContentChoice = {index: Int, delta: ContentDelta, finish_reason: Str?}
type ReasoningChoice = {index: Int, delta: ReasoningDelta, finish_reason: Str?}
type ToolChoice = {index: Int, delta: ToolDelta, finish_reason: Str?}
type RoleChunk = {id: Str, object: Str, model: Str, choices: List[RoleChoice]}
type ContentChunk = {id: Str, object: Str, model: Str, choices: List[ContentChoice]}
type ReasoningChunk = {id: Str, object: Str, model: Str, choices: List[ReasoningChoice]}
type ToolChunk = {id: Str, object: Str, model: Str, choices: List[ToolChoice]}
type CompletionMessage = {role: Str, content: Str, reasoning_content: Str?, tool_calls: List[ToolCallOut]?}
type CompletionChoice = {index: Int, message: CompletionMessage, finish_reason: Str}
type Usage = {prompt_tokens: Int, completion_tokens: Int, total_tokens: Int}
type Completion = {id: Str, object: Str, model: Str, choices: List[CompletionChoice], usage: Usage}
type ErrorBody = {message: Str, type: Str}
type ErrorDoc = {error: ErrorBody}
type ToolSchemaProperty = {type: Str?}
type ToolSchemaParameters = {properties: Map[Str, ToolSchemaProperty]?}

## Rejected-request error document.
export proc error_document(code: Str) -> Str {
  json.encode(ErrorDoc(error: ErrorBody(message: code, type: "invalid_request_error")))?
}

proc valid_tool_name(name: Str) -> Bool {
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

## Parse a chat completion request body with frozen defaults and exact codes.
export proc parse_chat_request(text: Str) -> Result[ChatRequest, Error] {
  let decoded = match json.decode(text) {
    Err(_) => {
      return Err(error.failure("request-json"))
    },
    Ok(value) => value
  }
  let file = match decoded.require(RawRequest) {
    Err(_) => {
      return Err(error.failure("request-schema"))
    },
    Ok(value) => value
  }
  if file.messages == null {
    return Err(error.failure("request-schema"))
  }
  let messages = file.messages ?? []
  if messages.len() == 0 {
    return Err(error.failure("request-empty-messages"))
  }
  let max_tokens = file.max_tokens ?? 64
  if max_tokens < 0 {
    return Err(error.failure("request-max-tokens"))
  }
  let temperature = file.temperature ?? 0.0
  let top_p = file.top_p ?? 1.0
  let top_k = file.top_k ?? 0
  generation.validate_sampler(generation.Sampler(temperature: temperature, top_k: top_k, top_p: top_p))?
  let seed = file.seed ?? 1
  if seed == 0 {
    return Err(error.failure("sampling-seed"))
  }
  let effort = file.reasoning_effort ?? "high"
  if effort != "low" and effort != "high" {
    return Err(error.failure("request-effort"))
  }
  var tools: List[generation.ToolDef] = []
  if let value = file.tools {
    for tool in value {
      if !valid_tool_name(tool.name) or tool.parameters == "" {
        return Err(error.failure("request-tools"))
      }
    }
    tools = value
  }
  Ok(ChatRequest(model: file.model ?? "", messages: messages, stream: file.stream ?? false,
                 max_tokens: max_tokens, temperature: temperature, top_p: top_p, top_k: top_k,
                 seed: seed, stop: file.stop ?? [], reasoning_effort: effort,
                 preserve_thinking: file.preserve_thinking ?? false,
                 enable_thinking: file.enable_thinking ?? true, tools: tools))
}

pure wire_content(content: Union[Str, List[WirePart]]?) -> Union[Str, List[glimmer_template.ContentPart]]? {
  if let value = content {
    match value {
      s is Str => {
        return s
      }
      parts is List[WirePart] => {
        var out: List[glimmer_template.ContentPart] = []
        for part in parts {
          out += [glimmer_template.ContentPart(type: part.type, text: part.text)]
        }
        return out
      }
    }
  }
  null
}

pure wire_tool_call_name(call: WireToolCall) -> Str {
  if let fn = call.function {
    if let value = fn.name {
      return value
    }
  }
  call.name ?? ""
}

pure wire_content_text(content: Union[Str, List[WirePart]]?) -> Str? {
  if let value = content {
    match value {
      s is Str => {
        return s
      }
      parts is List[WirePart] => {
        var out = ""
        for part in parts {
          out += part.text ?? ""
        }
        return out
      }
    }
  }
  null
}

proc wire_argument_text(call: WireToolCall) -> Result[Str, Error] {
  if let fn = call.function {
    if let text = fn.arguments {
      return Ok(text)
    }
  }
  if let value = call.arguments {
    if value is Str {
      return Ok(value)
    }
    return Ok(json.encode(value)?)
  }
  Ok("{}")
}

proc wire_tool_call(call: WireToolCall, index: Int) -> Result[glimmer_template.ToolCall, Error] {
  let arguments = wire_argument_text(call)?
  Ok(glimmer_template.ToolCall(id: call.id ?? f"call_{index}", type: call.type ?? "function",
    function: glimmer_template.ToolCallFunction(name: wire_tool_call_name(call), arguments: arguments)))
}

proc wire_to_message(message: WireMessage, index: Int) -> Result[glimmer_template.Message, Error] {
  var calls: List[glimmer_template.ToolCall] = []
  if let list = message.tool_calls {
    var i = 0
    for call in list {
      calls += [wire_tool_call(call, i)?]
      i += 1
    }
  }
  Ok(glimmer_template.Message(role: message.role, content: wire_content(message.content),
    reasoning_content: message.reasoning_content, reasoning: message.reasoning,
    recipient: message.recipient, end_turn: message.end_turn,
    tool_calls: if calls.len() == 0 { null } else { calls },
    name: message.name, tool_call_id: message.tool_call_id,
    render_timestamp: message.render_timestamp, timestamp: message.timestamp))
}

proc wire_parameters(tool: WireTool, item_span: wire_json.Span?, text: Str) -> Result[Str?, Error] {
  if let span = item_span {
    if let raw = wire_json.raw_nested(text, span, "function", "parameters")? {
      return Ok(raw)
    }
    if let raw = wire_json.raw_member(text, span, "parameters")? {
      return Ok(raw)
    }
  }
  if let fn = tool.function {
    if let value = fn.parameters {
      return Ok(json.encode(value)?)
    }
    return Ok(null)
  }
  if let value = tool.parameters {
    return Ok(json.encode(value)?)
  }
  Ok(null)
}

proc wire_member(tool: WireToolMember, span: wire_json.Span?, text: Str) -> Result[glimmer_template.ToolMember, Error] {
  var name = tool.name ?? ""
  var description = tool.description
  var deferring = tool.defer_loading
  var parameters: Str? = null
  var have_parameters = false
  if let fn = tool.function {
    if let value = fn.name {
      name = value
    }
    if description == null {
      description = fn.description
    }
    if deferring == null {
      deferring = fn.defer_loading
    }
    if let value = fn.parameters {
      parameters = json.encode(value)?
      have_parameters = true
    }
  }
  if !have_parameters {
    if let value = tool.parameters {
      parameters = json.encode(value)?
    }
  }
  if let item = span {
    if let raw = wire_json.raw_nested(text, item, "function", "parameters")? {
      parameters = raw
    } else if let raw = wire_json.raw_member(text, item, "parameters")? {
      parameters = raw
    }
  }
  if !valid_tool_name(name) {
    return Err(error.failure("request-tools"))
  }
  Ok(glimmer_template.ToolMember(name: name, description: description, parameters: parameters, defer_loading: deferring))
}

proc wire_templates(text: Str, tools: List[WireTool]?) -> Result[List[glimmer_template.Tool], Error> {
  var out: List[glimmer_template.Tool] = []
  let list = tools ?? []
  if list.len() == 0 {
    return Ok(out)
  }
  let root = wire_json.root_span(text)?
  var tool_spans: List[wire_json.Span] = []
  if let member = wire_json.find_member(text, root, "tools")? {
    tool_spans = wire_json.raw_items(text, member)?
  }
  var i = 0
  for tool in list {
    let item_span = if i < tool_spans.len() { tool_spans.get(i)? } else { null }
    let is_namespace = (tool.type ?? "") == "namespace"
    if is_namespace {
      var members: List[glimmer_template.ToolMember] = []
      var member_spans: List[wire_json.Span] = []
      if let item = item_span {
        if let member = wire_json.find_member(text, item, "tools")? {
          member_spans = wire_json.raw_items(text, member)?
        }
      }
      let member_list = tool.tools ?? []
      var j = 0
      for member in member_list {
        let mspan = if j < member_spans.len() { member_spans.get(j)? } else { null }
        members += [wire_member(member, mspan, text)?]
        j += 1
      }
      out += [glimmer_template.Tool(type: "namespace", name: tool.name ?? "", description: tool.description,
        parameters: null, defer_loading: tool.defer_loading, tools: members)]
    } else {
      let fn = tool.function
      var name = tool.name ?? ""
      var description = tool.description
      var deferring = tool.defer_loading
      if let value = fn {
        if let item = value.name {
          name = item
        }
        if description == null {
          description = value.description
        }
        if deferring == null {
          deferring = value.defer_loading
        }
      }
      if !valid_tool_name(name) {
        return Err(error.failure("request-tools"))
      }
      let parameters = wire_parameters(tool, item_span, text)?
      out += [glimmer_template.Tool(type: tool.type, name: name, description: description,
        parameters: parameters, defer_loading: deferring, tools: null)]
    }
    i += 1
  }
  Ok(out)
}

proc wire_synthetic_arguments(text: Str?) -> Map[Str, Str] {
  var out: Map[Str, Str] = map.empty()
  let raw = text ?? ""
  if raw == "" {
    return out
  }
  match json.decode(raw) {
    Err(_) => out,
    Ok(value) => {
      match value.require(Map[Str, Any]) {
        Err(_) => out,
        Ok(members) => {
          for key in members.keys() {
            let item = members.get(key)?
            match item {
              s is Str => {
                out = out.set(key, s)
              },
              else => {
                out = out.set(key, json.encode(item)?)
              }
            }
          }
          out
        }
      }
    }
  }
}

proc wire_synthetic_message(message: WireMessage, index: Int) -> generation.Message {
  var calls: List[generation.ToolCall] = []
  if let list = message.tool_calls {
    for call in list {
      var arguments: Map[Str, Str] = map.empty()
      match wire_argument_text(call) {
        Err(_) => {},
        Ok(raw) => {
          arguments = wire_synthetic_arguments(raw)
        }
      }
      calls += [generation.ToolCall(name: wire_tool_call_name(call), arguments: arguments)]
    }
  }
  var reasoning: Str? = message.reasoning_content
  if reasoning == null {
    reasoning = message.reasoning
  }
  generation.Message(role: message.role, content: wire_content_text(message.content),
    reasoning: reasoning, recipient: message.recipient,
    tool_calls: if calls.len() == 0 { null } else { calls })
}

## Parse an OpenAI/FX chat completion body, preserving tool schema order for the real template.
export proc parse_wire_chat_request(text: Str) -> Result[ChatRequest, Error] {
  let decoded = match json.decode(text) {
    Err(_) => {
      return Err(error.failure("request-json"))
    },
    Ok(value) => value
  }
  let file = match decoded.require(WireRequest) {
    Err(_) => {
      return Err(error.failure("request-schema"))
    },
    Ok(value) => value
  }
  if file.messages == null {
    return Err(error.failure("request-schema"))
  }
  let wire_messages = file.messages ?? []
  if wire_messages.len() == 0 {
    return Err(error.failure("request-empty-messages"))
  }
  let max_tokens = file.max_tokens ?? 64
  if max_tokens < 0 {
    return Err(error.failure("request-max-tokens"))
  }
  var temperature = 0.0
  if let value = file.temperature {
    match value {
      i is Int => {
        temperature = i.float()
      }
      f is Float => {
        temperature = f
      }
    }
  }
  var top_p = 1.0
  if let value = file.top_p {
    match value {
      i is Int => {
        top_p = i.float()
      }
      f is Float => {
        top_p = f
      }
    }
  }
  let top_k = file.top_k ?? 0
  generation.validate_sampler(generation.Sampler(temperature: temperature, top_k: top_k, top_p: top_p))?
  let seed = file.seed ?? 1
  if seed == 0 {
    return Err(error.failure("sampling-seed"))
  }
  var effort = file.reasoning_effort ?? "xhigh"
  var preserve = file.preserve_thinking ?? false
  var enable = file.enable_thinking ?? true
  if let kw = file.chat_template_kwargs {
    if let value = kw.reasoning_effort {
      effort = value
    }
    if let value = kw.preserve_thinking {
      preserve = value
    }
    if let value = kw.enable_thinking {
      enable = value
    }
  }
  if effort != "low" and effort != "medium" and effort != "high" and effort != "xhigh" {
    return Err(error.failure("request-effort"))
  }
  let real_tools = wire_templates(text, file.tools)?
  var messages: List[generation.Message] = []
  var real_messages: List[glimmer_template.Message] = []
  var index = 0
  for message in wire_messages {
    if message.role == "" {
      return Err(error.failure("request-schema"))
    }
    messages += [wire_synthetic_message(message, index)]
    real_messages += [wire_to_message(message, index)?]
    index += 1
  }
  var tools: List[generation.ToolDef] = []
  let wire_tool_list = file.tools ?? []
  var ti = 0
  for tool in wire_tool_list {
    if ti < real_tools.len() {
      let rt = real_tools.get(ti)?
      tools += [generation.ToolDef(name: rt.name, description: rt.description ?? "",
        parameters: rt.parameters ?? "{}")]
    }
    ti += 1
  }
  var response_format: Str? = null
  if file.response_format != null {
    let root = wire_json.root_span(text)?
    if let raw = wire_json.raw_member(text, root, "response_format")? {
      response_format = raw
    } else {
      response_format = json.encode(file.response_format)?
    }
  }
  Ok(ChatRequest(model: file.model ?? "", messages: messages, stream: file.stream ?? false,
                 max_tokens: max_tokens, temperature: temperature, top_p: top_p, top_k: top_k,
                 seed: seed, stop: file.stop ?? [], reasoning_effort: effort,
                 preserve_thinking: preserve, enable_thinking: enable, tools: tools,
                 real_messages: real_messages, real_tools: real_tools,
                 response_format: response_format, current_date: null))
}

## Render and tokenize the request prompt through the real or synthetic template policy.
export proc request_prompt(tok: tokenizer.Tokenizer, request: ChatRequest) -> Result[List[Int], Error] {
  if let messages = request.real_messages {
    let options = glimmer_template.TemplateOptions(tools: request.real_tools,
      reasoning_effort: request.reasoning_effort, response_format: request.response_format,
      add_generation_prompt: true, current_date: request.current_date)
    let text = glimmer_template.render_chat(messages, options)?
    return tokenizer.encode(tok, text)
  }
  let options = generation.TemplateOptions(tools: request.tools, enable_thinking: request.enable_thinking,
    reasoning_effort: request.reasoning_effort, preserve_thinking: request.preserve_thinking,
    add_generation_prompt: true)
  let text = generation.render_chat(request.messages, options)?
  tokenizer.encode(tok, text)
}

## Fresh think splitter state.
export proc think_new() -> ThinkState {
  ThinkState(open: false, pending: "")
}

proc push_delta(deltas: List[ThinkDelta], kind: Str, text: Str) -> List[ThinkDelta] {
  if text == "" {
    deltas
  } else {
    deltas + [ThinkDelta(kind: kind, text: text)]
  }
}

## Split one visible-stream delta into reasoning and content deltas.
export proc think_feed(state: ThinkState, text: Str) -> Result[ThinkFeed, Error] {
  let open_marker = "<think>"
  let close_marker = "</think>"
  var buffer = state.pending + text
  var open = state.open
  var deltas: List[ThinkDelta] = []
  while true {
    var first = -1
    var marker_len = 0
    var opens = false
    if let index = buffer.find(open_marker) {
      first = index
      marker_len = 7
      opens = true
    }
    if let index = buffer.find(close_marker) {
      if first < 0 or index < first {
        first = index
        marker_len = 8
        opens = false
      }
    }
    if first < 0 {
      break
    }
    let kind = if open { "reasoning" } else { "content" }
    deltas = push_delta(deltas, kind, buffer.byte_slice(0, first))
    open = opens
    buffer = buffer.byte_slice(first + marker_len)
  }
  var keep = 0
  var n = buffer.byte_len()
  var max_len = n
  if max_len > 7 {
    max_len = 7
  }
  var size = max_len
  while size > 0 and keep == 0 {
    let suffix = buffer.byte_slice(n - size, size)
    if open_marker.starts_with(suffix) or close_marker.starts_with(suffix) {
      keep = size
    }
    size -= 1
  }
  let ready = buffer.byte_slice(0, n - keep)
  let pending = buffer.byte_slice(n - keep, keep)
  let kind = if open { "reasoning" } else { "content" }
  deltas = push_delta(deltas, kind, ready)
  Ok(ThinkFeed(state: ThinkState(open: open, pending: pending), deltas: deltas))
}

proc to_recipient(head: Str) -> Str? {
  let n = head.byte_len()
  var start = 0
  while start + 3 <= n {
    if head.byte_slice(start, 3) == "to=" {
      var boundary = start == 0
      if start > 0 {
        let before = head.byte_at(start - 1) ?? 0
        let word = (before >= 48 and before <= 57) or (before >= 65 and before <= 90)
          or (before >= 97 and before <= 122) or before == 95
        if !word {
          boundary = true
        }
      }
      if boundary {
        var end = start + 3
        while end < n {
          let value = head.byte_at(end) ?? 0
          if value == 32 or value == 9 or value == 10 or value == 13 or value == 60 {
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

proc schema_type(doc: Any, tool_name: Str, param: Str) -> Str {
  let property = json.get(doc, [tool_name, "properties", param], null)
  if property == null {
    return ""
  }
  let kind = json.get(property, ["type"], null)
  match kind.require(Str) {
    Err(_) => "",
    Ok(text) => text
  }
}

proc coerce_argument(raw: Str, kind: Str) -> Str {
  if kind == "string" {
    return json.encode(raw)?
  }
  let trimmed = raw.trim()
  if kind == "boolean" {
    if trimmed == "true" {
      return "true"
    }
    if trimmed == "false" {
      return "false"
    }
    return json.encode(raw)?
  }
  if kind == "integer" {
    if let Ok(_) = trimmed.parse_int() {
      return trimmed
    }
    return json.encode(raw)?
  }
  if kind == "number" {
    if let Ok(_) = trimmed.parse_int() {
      return trimmed
    }
    if let Ok(_) = trimmed.parse_float() {
      return trimmed
    }
    return json.encode(raw)?
  }
  json.encode(raw)?
}

proc tool_doc(tools: List[generation.ToolDef]) -> Any {
  var m: Map[Str, Any] = map.empty()
  for tool in tools {
    match json.decode(tool.parameters) {
      Err(_) => (),
      Ok(doc) => {
        m = m.set(tool.name, doc)
      }
    }
  }
  m
}

proc extract_invokes(body: Str, request_id: Str, tools_doc: Any, start_index: Int,
                     out: List[ToolCallOut]) -> Result[List[ToolCallOut], Error] {
  var calls = out
  var index = start_index
  let open = "<atem:invoke name=\""
  let close = "</atem:invoke>"
  let param_open = "<atem:parameter name=\""
  let param_close = "</atem:parameter>"
  while true {
    let found = body.find(open, start: index) ?? -1
    if found < 0 {
      break
    }
    let name_start = found + open.byte_len()
    let quote = body.find("\"", start: name_start) ?? -1
    if quote < 0 {
      break
    }
    let name = body.byte_slice(name_start, quote - name_start)
    let gt = body.find(">", start: quote) ?? -1
    if gt < 0 {
      break
    }
    let inner_start = gt + 1
    let end = body.find(close, start: inner_start) ?? body.byte_len()
    let inner = body.byte_slice(inner_start, end - inner_start)
    var args: Map[Str, Str] = map.empty()
    var pos = 0
    while true {
      let param_found = inner.find(param_open, start: pos) ?? -1
      if param_found < 0 {
        break
      }
      let pstart = param_found + param_open.byte_len()
      let pquote = inner.find("\"", start: pstart) ?? -1
      if pquote < 0 {
        break
      }
      let pname = inner.byte_slice(pstart, pquote - pstart)
      let pgt = inner.find(">", start: pquote) ?? -1
      if pgt < 0 {
        break
      }
      let vstart = pgt + 1
      let vend = inner.find(param_close, start: vstart) ?? inner.byte_len()
      let raw = inner.byte_slice(vstart, vend - vstart)
      let kind = schema_type(tools_doc, name, pname)
      args = args.set(pname, coerce_argument(raw, kind)?)
      pos = vend + param_close.byte_len()
    }
    var args_json = "{"
    var first = true
    for key in args.keys() {
      if !first {
        args_json += ","
      }
      first = false
      args_json += json.encode(key)? + ":" + args.get(key)?
    }
    args_json += "}"
    let call_index = calls.len()
    calls += [ToolCallOut(id: f"call_{request_id}_{call_index}", type: "function",
                          function: ToolFunction(name: name, arguments: args_json))]
    if end >= body.byte_len() {
      break
    }
    index = end + close.byte_len()
  }
  Ok(calls)
}

## Extract ATEM tool calls from the raw generated text for the given tool definitions.
export proc extract_tool_calls(raw_text: Str, request_id: Str,
                               tools: List[generation.ToolDef]) -> Result[List[ToolCallOut], Error] {
  let tools_doc = tool_doc(tools)
  let markers = ["<|eom|>", "<|eot|>", "<|end_of_text|>", "<|start|>"]
  var calls: List[ToolCallOut] = []
  var pos = 0
  while true {
    let message_at = raw_text.find("<|message|>", start: pos) ?? -1
    if message_at < 0 {
      break
    }
    var header_start = pos
    if let start_at = raw_text.find("<|start|>", start: pos) {
      if start_at < message_at {
        header_start = start_at + 9
      }
    }
    let header = raw_text.byte_slice(header_start, message_at - header_start)
    let recipient = to_recipient(header)
    let body_start = message_at + 11
    var body_end = raw_text.byte_len()
    for marker in markers {
      let at = raw_text.find(marker, start: body_start) ?? -1
      if at >= 0 and at < body_end {
        body_end = at
      }
    }
    let skip = recipient == null or recipient == "self" or recipient == "user"
    if !skip and body_end > body_start {
      let body = raw_text.byte_slice(body_start, body_end - body_start)
      calls = extract_invokes(body, request_id, tools_doc, 0, calls)?
    }
    if body_end >= raw_text.byte_len() {
      break
    }
    pos = body_end
  }
  Ok(calls)
}

proc sse(frame_json: Str) -> Str {
  "data: " + frame_json + "\n\n"
}

proc frame_role(id: Str, model: Str) -> Str {
  let chunk = RoleChunk(id: "chatcmpl-" + id, object: "chat.completion.chunk", model: model,
                        choices: [RoleChoice(index: 0, delta: RoleDelta(role: "assistant"), finish_reason: null)])
  sse(json.encode(chunk)?)
}

proc frame_content(id: Str, model: Str, text: Str) -> Str {
  let chunk = ContentChunk(id: "chatcmpl-" + id, object: "chat.completion.chunk", model: model,
                           choices: [ContentChoice(index: 0, delta: ContentDelta(content: text), finish_reason: null)])
  sse(json.encode(chunk)?)
}

proc frame_reasoning(id: Str, model: Str, text: Str) -> Str {
  let chunk = ReasoningChunk(id: "chatcmpl-" + id, object: "chat.completion.chunk", model: model,
                             choices: [ReasoningChoice(index: 0, delta: ReasoningDelta(reasoning_content: text), finish_reason: null)])
  sse(json.encode(chunk)?)
}

proc frame_tools(id: Str, model: Str, calls: List[ToolCallOut]) -> Str {
  var deltas: List[ToolCallDelta] = []
  var index = 0
  for call in calls {
    deltas += [ToolCallDelta(index: index, id: call.id, type: "function", function: call.function)]
    index += 1
  }
  let chunk = ToolChunk(id: "chatcmpl-" + id, object: "chat.completion.chunk", model: model,
                        choices: [ToolChoice(index: 0, delta: ToolDelta(tool_calls: deltas), finish_reason: null)])
  sse(json.encode(chunk)?)
}

proc frame_final(id: Str, model: Str, reason: Str, prompt_tokens: Int, completion_tokens: Int) -> Str {
  let chunk = "{\"choices\":[{\"delta\":{},\"finish_reason\":" + json.encode(reason)?
    + ",\"index\":0}],\"id\":" + json.encode("chatcmpl-" + id)? + ",\"model\":" + json.encode(model)?
    + ",\"object\":\"chat.completion.chunk\",\"usage\":{\"completion_tokens\":" + f"{completion_tokens}"
    + ",\"prompt_tokens\":" + f"{prompt_tokens}" + ",\"total_tokens\":" + f"{prompt_tokens + completion_tokens}" + "}}"
  sse(chunk)
}

proc frame_done() -> Str {
  "data: [DONE]\n\n"
}

proc frame_error(code: Str) -> Str {
  sse(error_document(code))
}

## Append one frame to the server outbox.
export proc push_frame(server: Server, id: Str, is_stream: Bool, frame: Str, final: Bool) -> Server {
  var s = server
  s.outbox = s.outbox + [OutEvent(id: id, stream: is_stream, frame: frame, final: final)]
  s
}

type SlotUpdate = {server: Server, slot: Slot}

type TextSplit = {reasoning: Str, content: Str}

proc drain_think(server: Server, id: Str, slot: Slot, text: Str) -> Result[SlotUpdate, Error] {
  let feed = think_feed(slot.think, text)?
  var s = server
  var updated = slot
  updated.think = feed.state
  if updated.request.stream {
    for delta in feed.deltas {
      let frame = if delta.kind == "reasoning" {
        frame_reasoning(id, s.model, delta.text)
      } else {
        frame_content(id, s.model, delta.text)
      }
      s = push_frame(s, id, true, frame, false)
    }
  }
  Ok(SlotUpdate(server: s, slot: updated))
}

## Start a server with the given model, tokenizer, mode and capacity.
export proc start_server(model: Str, tok: tokenizer.Tokenizer, mode: Str, device: Str,
                         cfg: glimmer.Config, quant: glimmer.Quant, weights: Map[Str, Tensor],
                         fake_logits: Map[Str, List[List[Float]]], chunk: Int,
                         slots: Int) -> Result[Server, Error] {
  if mode != "fake" and mode != "native" {
    return Err(error.failure("server-mode"))
  }
  if chunk < 1 {
    return Err(error.failure("server-chunk"))
  }
  let admit = admission.start(slots)?
  let eot = match tok.specials.get("<|eot|>") {
    Err(_) => {
      return Err(error.failure("server-eos"))
    },
    Ok(value) => value
  }
  let end = match tok.specials.get("<|end_of_text|>") {
    Err(_) => {
      return Err(error.failure("server-eos"))
    },
    Ok(value) => value
  }
  let no_requests: Map[Str, Slot] = map.empty()
  let model_ceiling = cfg.max_position_embeddings
  let ctx_ceiling = if model_ceiling < 131072 { model_ceiling } else { 131072 }
  Ok(Server(model: model, tok: tok, mode: mode, device: device, cfg: cfg, quant: quant,
            weights: weights, fake_logits: fake_logits, chunk: chunk, eos: [eot, end],
            admit: admit, requests: no_requests, outbox: [], completed: 0, aborted: 0, failed: 0,
            generated: 0, real: tok.real, today: "", ctx_ceiling: ctx_ceiling, reply_ceiling: 16384))
}

proc fresh_generation(cfg: glimmer.Config, prompt: List[Int], seed: Int) -> generation.Generation {
  generation.Generation(tokens: [], text: "", reason: "", cache: generation.cache_empty(cfg), logits: [],
                        greedy: -1, rng: generation.Rng(state: seed), detok: tokenizer.Detok(first: true),
                        channel: generation.channel_new(), committed: "", pending: "",
                        pending_prompt: prompt, chunks_done: 0, teacher_pos: 0)
}

## Set the pinned date rendered by the real chat template.
export proc set_today(server: Server, today: Str) -> Server {
  var s = server
  s.today = today
  s
}

## Parse a request body using the server's wire or synthetic contract.
export proc parse_server_request(server: Server, body: Str) -> Result[ChatRequest, Error] {
  parse_request_for(server, body)
}

proc parse_request_for(server: Server, body: Str) -> Result[ChatRequest, Error] {
  var request = if server.real { parse_wire_chat_request(body)? } else { parse_chat_request(body)? }
  if server.real {
    request.current_date = server.today
  }
  request
}

proc enqueue_request(server: Server, id: Str, request: ChatRequest, prompt: List[Int],
                     restored: generation.Cache?) -> Result[Server, Error] {
  if request.model != server.model {
    return Err(error.failure("request-model"))
  }
  if request.max_tokens > server.reply_ceiling {
    return Err(error.failure("request-max-tokens"))
  }
  if prompt.len() > server.ctx_ceiling {
    return Err(error.failure("context-length"))
  }
  let admit = admission.submit(server.admit, id, prompt.len())?
  let base = fresh_generation(server.cfg, prompt, request.seed)
  var gen = base
  if let cache = restored {
    if cache.offset < 1 or cache.offset > prompt.len() {
      return Err(error.failure("restore-range"))
    }
    gen = generation.Generation(tokens: base.tokens, text: base.text, reason: base.reason,
      cache: cache, logits: base.logits, greedy: base.greedy, rng: base.rng, detok: base.detok,
      channel: base.channel, committed: base.committed, pending: base.pending,
      pending_prompt: prompt[cache.offset..prompt.len()], chunks_done: base.chunks_done,
      teacher_pos: base.teacher_pos)
  }
  let slot = Slot(request: request, prompt_len: prompt.len(), gen: gen, role_sent: false,
                  sent: "", think: think_new(), raw_text: "", step: 0, closed: false,
                  finish_reason: "", completion_tokens: 0)
  var s = server
  s.admit = admit
  s.requests = s.requests.set(id, slot)
  Ok(s)
}

## Enqueue an already parsed request and tokenized prompt. Codes are the rejection codes.
export proc submit_parsed(server: Server, id: Str, request: ChatRequest,
                          prompt: List[Int]) -> Result[Server, Error] {
  enqueue_request(server, id, request, prompt, null)
}

## Validate one chat body, enqueue it and prepare its slot. Codes are the rejection codes.
export proc submit(server: Server, id: Str, body: Str) -> Result[Server, Error] {
  let request = parse_request_for(server, body)?
  if request.model != server.model {
    return Err(error.failure("request-model"))
  }
  if request.max_tokens > server.reply_ceiling {
    return Err(error.failure("request-max-tokens"))
  }
  let prompt = request_prompt(server.tok, request)?
  submit_parsed(server, id, request, prompt)
}

## Enqueue an already parsed request whose prompt cache is restored to `matched` tokens.
export proc submit_restored_parsed(server: Server, id: Str, request: ChatRequest,
                                   prompt: List[Int], matched: Int,
                                   restored: generation.Cache) -> Result[Server, Error] {
  if request.model != server.model {
    return Err(error.failure("request-model"))
  }
  if request.max_tokens > server.reply_ceiling {
    return Err(error.failure("request-max-tokens"))
  }
  if matched <= 0 or matched >= prompt.len() or restored.offset != matched {
    return Err(error.failure("restore-range"))
  }
  enqueue_request(server, id, request, prompt, restored)
}

## The logits row a slot holds for its next token: the materialized host row when present, else
## the device logits tensor of the slot's scheduled greedy step, materialized on demand.
export proc slot_logits(server: Server, id: Str) -> Result[List[Float], Error] {
  let slot = match server.requests.get(id) {
    Err(_) => {
      return Ok([])
    },
    Ok(value) => value
  }
  if slot.gen.logits.len() > 0 {
    return Ok(slot.gen.logits)
  }
  if let step = slot.dev_step {
    return generation.step_logits(step)
  }
  Ok([])
}

## Validate one chat body, enqueue it and prepare its slot with a restored prefix cache.
export proc submit_restored(server: Server, id: Str, body: Str, matched: Int,
                            restored: generation.Cache) -> Result[Server, Error] {
  let request = parse_request_for(server, body)?
  let prompt = request_prompt(server.tok, request)?
  submit_restored_parsed(server, id, request, prompt, matched, restored)
}

## Record a client disconnect abort for the next tick.
export proc cancel(server: Server, id: Str) -> Server {
  var s = server
  s.admit = admission.abort(s.admit, id)
  s
}

proc drop_from_queues(state: admission.State, id: Str) -> admission.State {
  admission.State(slots: state.slots,
    waiting: [item for item in state.waiting if item != id],
    prefilling: [item for item in state.prefilling if item != id],
    running: [item for item in state.running if item != id],
    aborting: state.aborting)
}

proc finish_admission(server: Server, id: Str, aborted: Bool) -> Server {
  var s = server
  let next_admit = match admission.finish(s.admit, id) {
    Err(_) => drop_from_queues(s.admit, id),
    Ok(value) => value
  }
  s.admit = next_admit
  if aborted {
    s.aborted += 1
  } else {
    s.completed += 1
  }
  s
}

proc split_text(text: Str) -> Result[TextSplit, Error] {
  var reasoning = ""
  var content = ""
  let feed = think_feed(think_new(), text)?
  for delta in feed.deltas {
    if delta.kind == "reasoning" {
      reasoning += delta.text
    } else {
      content += delta.text
    }
  }
  let flushed = think_flush(feed.state)
  for delta in flushed.deltas {
    if delta.kind == "reasoning" {
      reasoning += delta.text
    } else {
      content += delta.text
    }
  }
  Ok(TextSplit(reasoning: reasoning, content: content))
}

proc think_flush(state: ThinkState) -> ThinkFeed {
  let kind = if state.open { "reasoning" } else { "content" }
  var deltas: List[ThinkDelta] = []
  deltas = push_delta(deltas, kind, state.pending)
  ThinkFeed(state: ThinkState(open: state.open, pending: ""), deltas: deltas)
}

proc flush_reasoning(server: Server, id: Str, slot: Slot) -> Result[SlotUpdate, Error] {
  let tail = think_flush(slot.think)
  var s = server
  var updated = slot
  updated.think = tail.state
  if updated.request.stream {
    for delta in tail.deltas {
      let frame = if delta.kind == "reasoning" {
        frame_reasoning(id, s.model, delta.text)
      } else {
        frame_content(id, s.model, delta.text)
      }
      s = push_frame(s, id, true, frame, false)
    }
  }
  Ok(SlotUpdate(server: s, slot: updated))
}

proc finish_reason_of(reason: Str) -> Str {
  if reason == "max-tokens" {
    "length"
  } else if reason == "tool_calls" {
    "tool_calls"
  } else if reason == "aborted" {
    "aborted"
  } else if reason == "server-error" {
    "error"
  } else {
    "stop"
  }
}

proc finalize_slot(server: Server, id: Str, internal_reason: Str,
                   final_text: Str) -> Result[Server, Error] {
  var s = server
  var slot = match s.requests.get(id) {
    Err(_) => {
      return Ok(s)
    },
    Ok(value) => value
  }
  if slot.closed {
    return Ok(s)
  }
  let extra = if final_text.starts_with(slot.sent) {
    final_text.byte_slice(slot.sent.byte_len())
  } else {
    final_text
  }
  let appended = drain_think(s, id, slot, extra)?
  s = appended.server
  slot = appended.slot
  slot.sent = final_text
  let flushed = flush_reasoning(s, id, slot)?
  s = flushed.server
  slot = flushed.slot
  var reason = internal_reason
  var calls: List[ToolCallOut] = []
  if internal_reason != "aborted" and internal_reason != "server-error" {
    calls = extract_tool_calls(slot.raw_text, id, slot.request.tools)?
    if calls.len() > 0 and (internal_reason == "stop-token" or internal_reason == "stop-string") {
      reason = "tool_calls"
    }
  }
  let finish = finish_reason_of(reason)
  slot.closed = true
  slot.finish_reason = finish
  if let step = slot.dev_step {
    # Keep the final step's logits row readable through slot_logits after closure.
    var closed_gen = slot.gen
    closed_gen.logits = generation.step_logits(step)?
    slot.gen = closed_gen
    s.pending_retire = s.pending_retire + [step]
    slot.dev_step = null
  }
  if slot.request.stream {
    if calls.len() > 0 {
      s = push_frame(s, id, true, frame_tools(id, s.model, calls), false)
    }
    if internal_reason == "aborted" {
      s = push_frame(s, id, true, frame_final(id, s.model, "aborted", slot.prompt_len, slot.completion_tokens), false)
    } else if internal_reason == "server-error" {
      s = push_frame(s, id, true, frame_error("server-error"), false)
    } else {
      s = push_frame(s, id, true, frame_final(id, s.model, finish, slot.prompt_len, slot.completion_tokens), true)
    }
    s = push_frame(s, id, true, frame_done(), true)
  } else {
    if internal_reason == "aborted" {
      s = push_frame(s, id, false, error_document_server("aborted"), true)
    } else if internal_reason == "server-error" {
      s = push_frame(s, id, false, error_document_server("server-error"), true)
    } else {
      let split = split_text(final_text)?
      let message = CompletionMessage(role: "assistant", content: split.content,
        reasoning_content: if split.reasoning == "" { null } else { split.reasoning },
        tool_calls: if calls.len() == 0 { null } else { calls })
      let usage = Usage(prompt_tokens: slot.prompt_len, completion_tokens: slot.completion_tokens,
                        total_tokens: slot.prompt_len + slot.completion_tokens)
      let doc = Completion(id: "chatcmpl-" + id, object: "chat.completion", model: s.model,
                           choices: [CompletionChoice(index: 0, message: message, finish_reason: finish)],
                           usage: usage)
      s = push_frame(s, id, false, json.encode(doc)?, true)
    }
  }
  s.requests = s.requests.set(id, slot)
  s = finish_admission(s, id, internal_reason == "aborted")
  if internal_reason == "server-error" {
    s.failed += 1
  }
  Ok(s)
}

proc error_document_server(code: Str) -> Str {
  json.encode(ErrorDoc(error: ErrorBody(message: code, type: "server_error")))?
}

proc final_text_of(gen: generation.Generation, internal_reason: Str) -> Result[Str, Error] {
  if internal_reason == "stop-string" {
    return Ok(gen.committed)
  }
  let done = generation.channel_finish(gen.channel)?
  Ok(gen.committed + gen.pending + done.visible)
}

proc close_slot(server: Server, id: Str, internal_reason: Str) -> Result[Server, Error] {
  var s = server
  let slot = match s.requests.get(id) {
    Err(_) => {
      return Ok(s)
    },
    Ok(value) => value
  }
  if slot.closed {
    return Ok(s)
  }
  if internal_reason == "aborted" or internal_reason == "server-error" {
    finalize_slot(s, id, internal_reason, "")
  } else {
    let text = final_text_of(slot.gen, internal_reason)?
    finalize_slot(s, id, internal_reason, text)
  }
}

## Advance the server by one tick: aborts, one prefill chunk per prefilling lane,
## then one batched decode token per running lane.
export proc tick(server: Server, paused: Bool, over_limit: Bool) -> Result[Server, Error] {
  var s = server
  # Steps retired by the previous accepted tick were already released by retire_replaced; a
  # rejected tick leaves its retired list to the caller's retry from the previous server.
  s.pending_retire = []
  let stepped = admission.step(s.admit, paused, over_limit)
  s.admit = stepped.state
  for id in stepped.aborted {
    s = close_slot(s, id, "aborted")?
  }
  let running_ids = s.admit.running
  let prefilling_ids = s.admit.prefilling
  for id in prefilling_ids {
    let current = match s.requests.get(id) {
      Err(_) => {
        continue
      },
      Ok(value) => value
    }
    if current.closed {
      continue
    }
    var slot = current
    if !slot.role_sent {
      if slot.request.stream {
        s = push_frame(s, id, true, frame_role(id, s.model), false)
      }
      slot.role_sent = true
      s.requests = s.requests.set(id, slot)
    }
    var gen = slot.gen
    if s.mode == "fake" {
      let script = match s.fake_logits.get(id) {
        Err(_) => {
          s = close_slot(s, id, "server-error")?
          continue
        },
        Ok(value) => value
      }
      if slot.step >= script.len() {
        s = close_slot(s, id, "server-error")?
        continue
      }
      gen.logits = script.get(slot.step)?
      slot.step += 1
      gen.pending_prompt = []
    } else {
      let pending = gen.pending_prompt
      var size = pending.len()
      if s.chunk < size {
        size = s.chunk
      }
      let piece = pending[0..size]
      let out = generation.forward_cached(s.cfg, s.quant, s.weights, piece, gen.cache, s.device)?
      gen.cache = out.cache
      gen.logits = out.logits
      gen.greedy = out.argmax
      gen.pending_prompt = pending[size..pending.len()]
      slot.prefill_tokens += size
    }
    slot.gen = gen
    s.requests = s.requests.set(id, slot)
    if slot.gen.pending_prompt.len() == 0 {
      let moved = match admission.prefilled(s.admit, id) {
        Err(_) => s.admit,
        Ok(value) => value
      }
      s.admit = moved
    }
  }
  var tokens_by_id: Map[Str, Int] = map.empty()
  var reasons_by_id: Map[Str, Str] = map.empty()
  var decode_ids: List[Str] = []
  var decode_tokens: List[Int] = []
  var lanes: List[generation.Lane] = []
  var active_ids: List[Str] = []
  for id in running_ids {
    match s.requests.get(id) {
      Err(_) => (),
      Ok(slot) => {
        if !slot.closed {
          active_ids += [id]
        }
      }
    }
  }
  # Pipelined greedy native decode applies while exactly one request is active: each tick
  # builds the next step from the pending step's device argmax (overlapping the pending
  # step's GPU work) before waiting for that argmax, and keeps the step's logits tensor in
  # the slot instead of materializing host logits every tick. Multi-lane ticks fall back to
  # decode_batch.
  let single_native = s.mode == "native" and active_ids.len() == 1
  for id in running_ids {
    let current = match s.requests.get(id) {
      Err(_) => {
        continue
      },
      Ok(value) => value
    }
    if current.closed {
      continue
    }
    var slot = current
    let request = slot.request
    if decode_stopped(slot.gen.tokens.len(), request.max_tokens, slot.gen.cache.offset, s.ctx_ceiling) {
      reasons_by_id = reasons_by_id.set(id, "max-tokens")
      continue
    }
    if single_native and request.temperature == 0.0 {
      var token = -1
      var installed = false
      if let step = slot.dev_step {
        # Schedule the successor from the device argmax first (its graph build overlaps the
        # pending step's GPU work), then wait only for the pending step's argmax.
        let next = generation.step_from_argmax(s.cfg, s.quant, s.weights, step, s.device)?
        token = generation.step_argmax(step)?
        var eos_step = false
        for eos_id in s.eos {
          if token == eos_id {
            eos_step = true
          }
        }
        if eos_step {
          reasons_by_id = reasons_by_id.set(id, "stop-token")
          continue
        }
        if token < 0 or token >= s.cfg.vocab_size {
          reasons_by_id = reasons_by_id.set(id, "server-error")
          continue
        }
        var gen = slot.gen
        gen.cache = next.cache
        gen.logits = []
        gen.greedy = -1
        slot.gen = gen
        slot.dev_step = next
        s.pending_retire = s.pending_retire + [step]
        s.requests = s.requests.set(id, slot)
        tokens_by_id = tokens_by_id.set(id, token)
        installed = true
      } else if slot.gen.greedy >= 0 or slot.gen.logits.len() > 0 {
        if slot.gen.greedy >= 0 {
          token = slot.gen.greedy
        } else {
          token = generation.argmax_index(slot.gen.logits)?
        }
        var eos_step = false
        for eos_id in s.eos {
          if token == eos_id {
            eos_step = true
          }
        }
        if eos_step {
          reasons_by_id = reasons_by_id.set(id, "stop-token")
          continue
        }
        if token < 0 or token >= s.cfg.vocab_size {
          reasons_by_id = reasons_by_id.set(id, "server-error")
          continue
        }
        let step = generation.step_from_token(s.cfg, s.quant, s.weights, token, slot.gen.cache, s.device)?
        var gen = slot.gen
        gen.cache = step.cache
        gen.logits = []
        gen.greedy = -1
        slot.gen = gen
        slot.dev_step = step
        s.requests = s.requests.set(id, slot)
        tokens_by_id = tokens_by_id.set(id, token)
        installed = true
      } else {
        reasons_by_id = reasons_by_id.set(id, "server-error")
      }
      if installed {
        continue
      }
    }
    if let step = slot.dev_step {
      # Multi-lane fallback: materialize the pending device step back to host logits.
      let token0 = generation.step_argmax(step)?
      let row = generation.step_logits(step)?
      var gen = slot.gen
      gen.cache = step.cache
      gen.logits = row
      gen.greedy = token0
      slot.gen = gen
      slot.dev_step = null
      s.pending_retire = s.pending_retire + [step]
      s.requests = s.requests.set(id, slot)
    }
    let sampler = generation.Sampler(temperature: request.temperature, top_k: request.top_k,
                                     top_p: request.top_p)
    let picked = if sampler.temperature == 0.0 and slot.gen.greedy >= 0 {
      generation.sample_greedy(sampler, slot.gen.rng, slot.gen.greedy)?
    } else if slot.gen.logits.len() == 0 {
      reasons_by_id = reasons_by_id.set(id, "server-error")
      continue
    } else {
      generation.sample(slot.gen.logits, sampler, slot.gen.rng)?
    }
    var gen = slot.gen
    gen.rng = picked.rng
    slot.gen = gen
    s.requests = s.requests.set(id, slot)
    let token = picked.token
    var eos = false
    for eos_id in s.eos {
      if token == eos_id {
        eos = true
      }
    }
    if eos {
      reasons_by_id = reasons_by_id.set(id, "stop-token")
      continue
    }
    if token < 0 or token >= s.cfg.vocab_size {
      reasons_by_id = reasons_by_id.set(id, "server-error")
      continue
    }
    tokens_by_id = tokens_by_id.set(id, token)
    decode_ids += [id]
    decode_tokens += [token]
    lanes += [generation.Lane(cache: slot.gen.cache, logits: slot.gen.logits)]
  }
  var next_lanes: List[generation.Lane] = []
  if s.mode == "native" and lanes.len() > 0 {
    next_lanes = generation.decode_batch(s.cfg, s.quant, s.weights, lanes, decode_tokens, s.device)?
  } else if s.mode == "native" {
    next_lanes = []
  } else {
    for id in decode_ids {
      let slot = s.requests.get(id)?
      let script = match s.fake_logits.get(id) {
        Err(_) => {
          next_lanes += [generation.Lane(cache: slot.gen.cache, logits: [])]
          continue
        },
        Ok(value) => value
      }
      var logits: List[Float] = []
      if slot.step < script.len() {
        logits = script.get(slot.step)?
      }
      var updated = slot
      updated.step += 1
      s.requests = s.requests.set(id, updated)
      next_lanes += [generation.Lane(cache: slot.gen.cache, logits: logits)]
    }
  }
  for id in running_ids {
    match tokens_by_id.get(id) {
      Ok(token) => {
      let current = match s.requests.get(id) {
        Err(_) => {
          continue
        },
        Ok(value) => value
      }
      if current.closed {
        continue
      }
      var slot = current
      let request = slot.request
      var gen = slot.gen
      var lane_index = -1
      for i in range(decode_ids.len()) {
        if decode_ids.get(i)? == id {
          lane_index = i
        }
      }
      if lane_index >= 0 {
        let next = next_lanes.get(lane_index)?
        gen.cache = next.cache
        gen.logits = next.logits
        gen.greedy = next.argmax
      }
      gen.tokens = gen.tokens + [token]
      slot.completion_tokens += 1
      s.generated += 1
      let segment = tokenizer.segment(s.tok, token)?
      slot.raw_text += segment
      let step = tokenizer.detok_add(s.tok, gen.detok, token)?
      gen.detok = step.detok
      let delta = generation.channel_feed(gen.channel, step.text)?
      gen.channel = delta.state
      gen.pending += delta.visible
      let stop_at = earliest_stop_index(gen.pending, request.stop)
      if stop_at >= 0 {
        gen.committed += gen.pending.byte_slice(0, stop_at)
        gen.pending = ""
        slot.gen = gen
        s.requests = s.requests.set(id, slot)
        s = close_slot(s, id, "stop-string")?
        continue
      }
      let keep = stop_suffix_length(gen.pending, request.stop)
      let pending_len = gen.pending.byte_len()
      if pending_len > keep {
        gen.committed += gen.pending.byte_slice(0, pending_len - keep)
        gen.pending = gen.pending.byte_slice(pending_len - keep, keep)
      }
      slot.gen = gen
      let new_committed = gen.committed
      if new_committed.starts_with(slot.sent) and new_committed.byte_len() > slot.sent.byte_len() {
        let extra = new_committed.byte_slice(slot.sent.byte_len())
        slot.sent = new_committed
        let appended = drain_think(s, id, slot, extra)?
        s = appended.server
        slot = appended.slot
      }
      s.requests = s.requests.set(id, slot)
      if slot.gen.tokens.len() >= request.max_tokens {
        s = close_slot(s, id, "max-tokens")?
      }
      },
      Err(_) => {
        match reasons_by_id.get(id) {
          Ok(reason) => {
            s = close_slot(s, id, reason)?
          },
          Err(_) => ()
        }
      }
    }
  }
  Ok(s)
}


proc earliest_stop_index(text: Str, stops: List[Str]) -> Int {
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

proc stop_suffix_length(text: Str, stops: List[Str]) -> Int {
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
    let suffix = text.byte_slice(n - size, size)
    for stop in stops {
      if stop.byte_len() >= size and stop.starts_with(suffix) {
        return size
      }
    }
    size -= 1
  }
  0
}

## Fail every tracked request with a server error and clear the queues.
export proc fail_all(server: Server) -> Result[Server, Error] {
  var s = server
  let failure = admission.fail_all(s.admit)
  s.admit = failure.state
  for id in failure.failed {
    s = close_slot(s, id, "server-error")?
  }
  Ok(s)
}

## Drain the outbox frames.
export proc take_events(server: Server) -> Events {
  var s = server
  let events = s.outbox
  s.outbox = []
  Events(server: s, events: events)
}


## Close the KV caches a tick replaced, once the ticked server is accepted. Tick itself never
## closes: a caller that rejects its ticked server (a failed prefix-cache commit) retries the
## tick from the previous server, whose caches must still be live. A replaced cache has moved
## to a new offset, which identifies it without comparing tensor handles.
export proc retire_replaced(prior: Server, next: Server) -> Result[Unit, Error] {
  for step in next.pending_retire {
    generation.step_release(step)?
  }
  for id in prior.requests.keys() {
    let old_slot = match prior.requests.get(id) {
      Err(_) => {
        continue
      },
      Ok(value) => value
    }
    let new_slot = match next.requests.get(id) {
      Err(_) => {
        continue
      },
      Ok(value) => value
    }
    if old_slot.gen.cache.offset != new_slot.gen.cache.offset {
      generation.cache_retire(old_slot.gen.cache, new_slot.gen.cache)?
    }
  }
  Ok(())
}

## One guarded scheduler tick: the next guard state and the server after ticking.
export type GuardStep = {server: Server, guard: memory.State}

## True when a running slot reached its reply-token limit or the context ceiling.
export pure decode_stopped(generated_tokens: Int, max_tokens: Int, cache_offset: Int, ctx_ceiling: Int) -> Bool {
  generated_tokens >= max_tokens or cache_offset >= ctx_ceiling
}

## Advance the server one tick while driving paused/over_limit from the host-memory guard.
## `available` is the observed free memory for sampling ticks; when null the host is sampled.
export proc tick_guarded(server: Server, gate: memory.State, paused: Bool, available: Int?) -> Result[GuardStep, Error] {
  var next = gate
  if memory.due(gate) {
    var sampled = true
    var reading = 0
    if let value = available {
      reading = value
    } else {
      let host = system.memory()?
      reading = host.available
      if host.available <= 0 and host.free <= 0 and host.swap_total <= 0 {
        sampled = false
      }
    }
    if sampled {
      next = memory.observe(gate, reading)?
    } else {
      next = memory.advance(gate)
    }
  } else {
    next = memory.advance(gate)
  }
  let ticked = tick(server, paused, memory.over_limit(next))?
  Ok(GuardStep(server: ticked, guard: next))
}
