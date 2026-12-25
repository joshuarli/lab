##! Pure XSH renderer for the pinned Muse Glimmer 1.5 chat template.
##!
##! Matches transformers apply_chat_template(tokenize=False) over the pinned
##! chat_template.jinja for text-only OpenAI chat requests. Raw JSON options
##! (tool parameters, tool-call arguments, response_format) are parsed while
##! preserving member order and re-emitted with Python json.dumps semantics
##! (ensure_ascii=False, separators (", ", ": "), insertion order, Python
##! float repr). The renderer starts with <|begin_of_text|>.

## One part in a message content list.
export type ContentPart = {
  type: Str? = null,
  text: Str? = null,
}

## String content or a list of content parts.
export type MessageContent = Union[Str, List[ContentPart]]

## One tool-call function name and raw JSON arguments text.
export type ToolCallFunction = {
  name: Str,
  arguments: Str? = null,
}

## One assistant tool call. `arguments` is raw JSON text and must decode to an object.
export type ToolCall = {
  id: Str? = null,
  type: Str? = null,
  function: ToolCallFunction,
}

## One OpenAI chat message. `timestamp` is a string (strftime timestamps are not admitted).
export type Message = {
  role: Str,
  content: MessageContent? = null,
  reasoning_content: Str? = null,
  reasoning: Str? = null,
  recipient: Str? = null,
  end_turn: Bool? = null,
  tool_calls: List[ToolCall]? = null,
  name: Str? = null,
  tool_call_id: Str? = null,
  render_timestamp: Bool? = null,
  timestamp: Str? = null,
}

## One function schema inside a namespace tool.
export type ToolMember = {
  name: Str,
  description: Str? = null,
  parameters: Str? = null,
  defer_loading: Bool? = null,
}

## One tool definition. `type == "namespace"` uses `tools`; other tools use the
## same fields directly. `parameters` is raw JSON text; null is absent.
export type Tool = {
  type: Str? = null,
  name: Str,
  description: Str? = null,
  parameters: Str? = null,
  defer_loading: Bool? = null,
  tools: List[ToolMember]? = null,
}

## Chat template options.
## `reasoning_effort`: null/empty selects "xhigh"; one of low, medium, high, xhigh.
## `response_format`: raw JSON text; null is absent. Only a matching json_schema shape contributes.
## `cutoff_date`: null selects the template default "2026-02-28".
## `current_date`: null or empty omits the "Current date:" part; a string renders it.
## `deferred_render_mode`: null selects "tool_name_and_description".
## Error messages: "Unsupported reasoning_effort: <effort>. Expected one of: low, medium, high, xhigh.";
## "This chat template requires tool_call.function.arguments to be a dict (mapping). The jinja
## sandbox has no JSON parser, so deserialize the arguments string before calling apply_chat_template."
## (also returned for missing or malformed arguments text); "tool message has no name and no
## matching tool_call_id"; "Cannot apply chat template to an empty conversation. Provide at least
## one message."; "glimmer-template-json" for malformed raw parameters or response_format JSON;
## "glimmer-template-float" if a finite float cannot be formatted. Image and video content parts
## render the template's <|patch|>/<|video|> placeholders; string timestamps are admitted and
## strftime datetime timestamps are not. OpenAI function wrappers are lifted into Tool fields.
export type TemplateOptions = {
  tools: List[Tool]? = null,
  reasoning_effort: Str? = null,
  response_format: Str? = null,
  add_generation_prompt: Bool? = null,
  cutoff_date: Str? = null,
  current_date: Str? = null,
  deferred_render_mode: Str? = null,
}

type JEntry = {key: Str, node: Int}

type JNode = {
  kind: Int,
  flag: Bool = false,
  int_val: Int = 0,
  float_val: Float = 0.0,
  str_val: Str = "",
  items: List[Int] = [],
  entries: List[JEntry] = [],
}

type JDoc = {nodes: List[JNode]}

type ParsedJson = {doc: JDoc, root: Int}

type ParseStep = {doc: JDoc, node: Int, pos: Int}

type StrStep = {text: Str, pos: Int}

type NumStep = {node: JNode, pos: Int}

const BOS_TOKEN = "<|begin_of_text|>"
const EMPTY_SCHEMA = "{\"type\": \"object\", \"properties\": {}, \"additionalProperties\": false}"
const ERR_ARGUMENTS = "This chat template requires tool_call.function.arguments to be a dict (mapping). The jinja sandbox has no JSON parser, so deserialize the arguments string before calling apply_chat_template."
const ERR_TOOL_NAME = "tool message has no name and no matching tool_call_id"
const ERR_JSON = "glimmer-template-json"
const ERR_FLOAT = "glimmer-template-float"
const ERR_EMPTY = "Cannot apply chat template to an empty conversation. Provide at least one message."
const EFFORT_PREFIX = "Unsupported reasoning_effort: "
const EFFORT_SUFFIX = ". Expected one of: low, medium, high, xhigh."

const TOOLS_HEADER = "In this environment you have access to a set of tools you can use to answer the user's question.\n\nYou can invoke a function by writing a \"<atem:function_calls>\" block like the following:\n<atem:function_calls>\n<atem:invoke name=\"$FUNCTION_NAME\">\n<atem:parameter name=\"$PARAMETER_NAME\">$PARAMETER_VALUE</atem:parameter>\n...\n</atem:invoke>\n</atem:function_calls>\n\nString and scalar parameters should be specified as is, while lists and objects should use JSON format. Note that spaces for string values are not stripped. The output is not expected to be valid XML and is parsed with regular expressions.\nHere are the functions available in JSONSchema format:\n"

const TOOLS_FOOTER = "Here are examples of how to call functions in the tool set. To make parallel tool calls, emit each call as its own message (one tool call per message) in consecutive messages, as shown below:\n(If the tool namespace is not specified, invoke the function directly as `example_function_name_1` rather than `example_tool_name_1.example_function_name_1`)\n\nto=example_tool_name_1.example_function_name_1\n\n<atem:function_calls>\n<atem:invoke name=\"example_tool_name_1.example_function_name_1\">\n<atem:parameter name=\"example_parameter_1\">value_1</atem:parameter>\n</atem:invoke>\n</atem:function_calls>\n\nto=example_tool_name_2.example_function_name_2\n\n<atem:function_calls>\n<atem:invoke name=\"example_tool_name_2.example_function_name_2\">\n<atem:parameter name=\"example_parameter_2\">This is the value for the second parameter\nthat can span\n\"multiple\" lines\n</atem:parameter>\n<atem:parameter name=\"example_parameter_3\">value_3</atem:parameter>\n</atem:invoke>\n</atem:function_calls>\n\nTool Use Constraints:\nYou can only invoke one tool call in a single message. To invoke multiple tools in parallel, emit them across separate messages in the same assistant turn, one per message."

const RECIPIENTS_HEADER = "Use the appropriate recipient for each message:\n\n- \"self\": private reasoning and tool planning.\n- \"commentary\": user-visible intermediate updates while the assistant will continue working, including messages sent to the user before or between tool calls.\n"

const RECIPIENTS_TOOL_LINE = "- \"tool\" or \"[tool name]\": the name of the tool to call.\n"

const RECIPIENTS_USER = "- \"user\": messages that end the assistant turn, such as a completed response or clarification question that waits for the user's reply; do not use for pre-tool updates or partial responses.\n"

pure json_error() -> Error {
  error.failure(ERR_JSON)
}

pure skip_ws(text: Str, pos: Int) -> Int {
  let n = text.byte_len()
  var p = pos
  while p < n {
    let b = text.byte_at(p) ?? -1
    if b == 32 or b == 9 or b == 10 or b == 13 {
      p += 1
    } else {
      break
    }
  }
  p
}

pure hex_val(b: Int) -> Int? {
  if b >= 48 and b <= 57 {
    return b - 48
  }
  if b >= 65 and b <= 70 {
    return b - 55
  }
  if b >= 97 and b <= 102 {
    return b - 87
  }
  null
}

pure hex4(text: Str, pos: Int) -> Int? {
  var value = 0
  var i = 0
  while i < 4 {
    let b = text.byte_at(pos + i) ?? -1
    if let digit = hex_val(b) {
      value = value * 16 + digit
    } else {
      return null
    }
    i += 1
  }
  value
}

pure utf8_scalar(cp: Int) -> Result[Str, Error] {
  if cp < 0 or cp > 1114111 or (cp >= 55296 and cp <= 57343) {
    return Err(json_error())
  }
  var values: List[Int] = []
  if cp < 128 {
    values += [cp]
  } else if cp < 2048 {
    values += [192 + (cp / 64), 128 + (cp % 64)]
  } else if cp < 65536 {
    values += [224 + (cp / 4096), 128 + ((cp / 64) % 64), 128 + (cp % 64)]
  } else {
    values += [240 + (cp / 262144), 128 + ((cp / 4096) % 64), 128 + ((cp / 64) % 64), 128 + (cp % 64)]
  }
  let raw = bytes.from_ints(values)?
  let text = raw.utf8()?
  Ok(text)
}

pure parse_string(text: Str, pos: Int) -> Result[StrStep, Error] {
  if (text.byte_at(pos) ?? -1) != 34 {
    return Err(json_error())
  }
  let n = text.byte_len()
  var p = pos + 1
  var run_start = p
  var out = ""
  while p < n {
    let b = text.byte_at(p) ?? -1
    if b == 34 {
      if p > run_start {
        out += text.byte_slice(run_start, p - run_start)
      }
      return Ok(StrStep(text: out, pos: p + 1))
    }
    if b == 92 {
      if p > run_start {
        out += text.byte_slice(run_start, p - run_start)
      }
      p += 1
      let e = text.byte_at(p) ?? -1
      if e == 34 {
        out += "\""
        p += 1
      } else if e == 92 {
        out += "\\"
        p += 1
      } else if e == 47 {
        out += "/"
        p += 1
      } else if e == 98 {
        out += "\u{8}"
        p += 1
      } else if e == 102 {
        out += "\u{c}"
        p += 1
      } else if e == 110 {
        out += "\n"
        p += 1
      } else if e == 114 {
        out += "\r"
        p += 1
      } else if e == 116 {
        out += "\t"
        p += 1
      } else if e == 117 {
        let hi = hex4(text, p + 1)
        if hi == null {
          return Err(json_error())
        }
        var cp = hi ?? 0
        var next = p + 5
        if cp >= 55296 and cp <= 56319 {
          if (text.byte_at(next) ?? -1) != 92 or (text.byte_at(next + 1) ?? -1) != 117 {
            return Err(json_error())
          }
          let lo = hex4(text, next + 2)
          if lo == null {
            return Err(json_error())
          }
          let lov = lo ?? 0
          if lov < 56320 or lov > 57343 {
            return Err(json_error())
          }
          cp = 65536 + ((cp - 55296) * 1024) + (lov - 56320)
          next += 6
        } else if cp >= 56320 and cp <= 57343 {
          return Err(json_error())
        }
        out += utf8_scalar(cp)?
        p = next
      } else {
        return Err(json_error())
      }
      run_start = p
      continue
    }
    if b < 32 {
      return Err(json_error())
    }
    p += 1
  }
  Err(json_error())
}

pure parse_number(text: Str, pos: Int) -> Result[NumStep, Error] {
  var p = pos
  if (text.byte_at(p) ?? -1) == 45 {
    p += 1
  }
  let first = text.byte_at(p) ?? -1
  if first == 48 {
    p += 1
  } else if first >= 49 and first <= 57 {
    p += 1
    while true {
      let d = text.byte_at(p) ?? -1
      if d >= 48 and d <= 57 {
        p += 1
      } else {
        break
      }
    }
  } else {
    return Err(json_error())
  }
  var is_float = false
  if (text.byte_at(p) ?? -1) == 46 {
    is_float = true
    p += 1
    let first_frac = text.byte_at(p) ?? -1
    if first_frac < 48 or first_frac > 57 {
      return Err(json_error())
    }
    while true {
      let d = text.byte_at(p) ?? -1
      if d >= 48 and d <= 57 {
        p += 1
      } else {
        break
      }
    }
  }
  let eb = text.byte_at(p) ?? -1
  if eb == 101 or eb == 69 {
    is_float = true
    p += 1
    let sb = text.byte_at(p) ?? -1
    if sb == 43 or sb == 45 {
      p += 1
    }
    let first_exp = text.byte_at(p) ?? -1
    if first_exp < 48 or first_exp > 57 {
      return Err(json_error())
    }
    while true {
      let d = text.byte_at(p) ?? -1
      if d >= 48 and d <= 57 {
        p += 1
      } else {
        break
      }
    }
  }
  let token = text.byte_slice(pos, p - pos)
  if is_float {
    let value = token.parse_float()?
    if value != value or value > 1.7976931348623157e308 or value < -1.7976931348623157e308 {
      return Err(json_error())
    }
    Ok(NumStep(node: JNode(kind: 3, float_val: value), pos: p))
  } else {
    let value = token.parse_int_decimal()?
    Ok(NumStep(node: JNode(kind: 2, int_val: value), pos: p))
  }
}

pure literal_at(text: Str, pos: Int, lit: Str) -> Bool {
  let size = lit.byte_len()
  if pos + size > text.byte_len() {
    return false
  }
  text.byte_slice(pos, size) == lit
}

pure parse_value(text: Str, pos: Int, doc: JDoc) -> Result[ParseStep, Error] {
  let p = skip_ws(text, pos)
  let b = text.byte_at(p) ?? -1
  if b == 110 {
    if !literal_at(text, p, "null") {
      return Err(json_error())
    }
    let idx = doc.nodes.len()
    let nodes = doc.nodes + [JNode(kind: 0)]
    return Ok(ParseStep(doc: JDoc(nodes: nodes), node: idx, pos: p + 4))
  }
  if b == 116 {
    if !literal_at(text, p, "true") {
      return Err(json_error())
    }
    let idx = doc.nodes.len()
    let nodes = doc.nodes + [JNode(kind: 1, flag: true)]
    return Ok(ParseStep(doc: JDoc(nodes: nodes), node: idx, pos: p + 4))
  }
  if b == 102 {
    if !literal_at(text, p, "false") {
      return Err(json_error())
    }
    let idx = doc.nodes.len()
    let nodes = doc.nodes + [JNode(kind: 1, flag: false)]
    return Ok(ParseStep(doc: JDoc(nodes: nodes), node: idx, pos: p + 5))
  }
  if b == 34 {
    let step = parse_string(text, p)?
    let idx = doc.nodes.len()
    let nodes = doc.nodes + [JNode(kind: 4, str_val: step.text)]
    return Ok(ParseStep(doc: JDoc(nodes: nodes), node: idx, pos: step.pos))
  }
  if b == 45 or (b >= 48 and b <= 57) {
    let num = parse_number(text, p)?
    let idx = doc.nodes.len()
    let nodes = doc.nodes + [num.node]
    return Ok(ParseStep(doc: JDoc(nodes: nodes), node: idx, pos: num.pos))
  }
  if b == 91 {
    var q = skip_ws(text, p + 1)
    var nodes = doc.nodes
    var items: List[Int] = []
    if (text.byte_at(q) ?? -1) == 93 {
      let idx = nodes.len()
      return Ok(ParseStep(doc: JDoc(nodes: nodes + [JNode(kind: 5)]), node: idx, pos: q + 1))
    }
    while true {
      let child = parse_value(text, q, JDoc(nodes: nodes))?
      nodes = child.doc.nodes
      items += [child.node]
      q = skip_ws(text, child.pos)
      let sep = text.byte_at(q) ?? -1
      if sep == 44 {
        q = skip_ws(text, q + 1)
        continue
      }
      if sep == 93 {
        let idx = nodes.len()
        return Ok(ParseStep(doc: JDoc(nodes: nodes + [JNode(kind: 5, items: items)]), node: idx, pos: q + 1))
      }
      return Err(json_error())
    }
  }
  if b == 123 {
    var q = skip_ws(text, p + 1)
    var nodes = doc.nodes
    var entries: List[JEntry] = []
    if (text.byte_at(q) ?? -1) == 125 {
      let idx = nodes.len()
      return Ok(ParseStep(doc: JDoc(nodes: nodes + [JNode(kind: 6)]), node: idx, pos: q + 1))
    }
    while true {
      let key_step = parse_string(text, q)?
      q = skip_ws(text, key_step.pos)
      if (text.byte_at(q) ?? -1) != 58 {
        return Err(json_error())
      }
      q = skip_ws(text, q + 1)
      let child = parse_value(text, q, JDoc(nodes: nodes))?
      nodes = child.doc.nodes
      var found = false
      var next_entries: List[JEntry] = []
      for entry in entries {
        if entry.key == key_step.text {
          next_entries += [JEntry(key: entry.key, node: child.node)]
          found = true
        } else {
          next_entries += [entry]
        }
      }
      if !found {
        next_entries += [JEntry(key: key_step.text, node: child.node)]
      }
      entries = next_entries
      q = skip_ws(text, child.pos)
      let sep = text.byte_at(q) ?? -1
      if sep == 44 {
        q = skip_ws(text, q + 1)
        continue
      }
      if sep == 125 {
        let idx = nodes.len()
        return Ok(ParseStep(doc: JDoc(nodes: nodes + [JNode(kind: 6, entries: entries)]), node: idx, pos: q + 1))
      }
      return Err(json_error())
    }
  }
  Err(json_error())
}

pure parse_json(text: Str) -> Result[ParsedJson, Error] {
  let start = skip_ws(text, 0)
  if start >= text.byte_len() {
    return Err(json_error())
  }
  let step = parse_value(text, start, JDoc(nodes: []))?
  if skip_ws(text, step.pos) != text.byte_len() {
    return Err(json_error())
  }
  Ok(ParsedJson(doc: step.doc, root: step.node))
}

pure jnode(doc: JDoc, index: Int) -> JNode {
  doc.nodes.get(index) ?? JNode(kind: 0)
}

pure jmember(doc: JDoc, index: Int, key: Str) -> Int? {
  let node = jnode(doc, index)
  var found: Int? = null
  for entry in node.entries {
    if entry.key == key {
      found = entry.node
    }
  }
  found
}

pure jfalsy(node: JNode) -> Bool {
  if node.kind == 0 {
    return true
  }
  if node.kind == 1 {
    return !node.flag
  }
  if node.kind == 2 {
    return node.int_val == 0
  }
  if node.kind == 3 {
    return node.float_val == 0.0
  }
  if node.kind == 4 {
    return node.str_val == ""
  }
  if node.kind == 5 {
    return node.items.len() == 0
  }
  if node.kind == 6 {
    return node.entries.len() == 0
  }
  true
}

pure json_string(text: Str) -> Str {
  let hex_digits = "0123456789abcdef"
  var out = "\""
  for ch in text {
    let cp = ch.ord() ?? 0
    if cp == 34 {
      out += "\\\""
    } else if cp == 92 {
      out += "\\\\"
    } else if cp == 8 {
      out += "\\b"
    } else if cp == 12 {
      out += "\\f"
    } else if cp == 10 {
      out += "\\n"
    } else if cp == 13 {
      out += "\\r"
    } else if cp == 9 {
      out += "\\t"
    } else if cp < 32 {
      out += "\\u00" + hex_digits[cp / 16 .. cp / 16 + 1] + hex_digits[cp % 16 .. cp % 16 + 1]
    } else {
      out += ch
    }
  }
  out + "\""
}

pure py_float_repr(value: Float) -> Result[Str, Error] {
  let probe = value.format_number(conversion: "e", precision: 0)?
  let negative = probe.starts_with("-")
  if value == 0.0 {
    if negative {
      return Ok("-0.0")
    }
    return Ok("0.0")
  }
  var chosen = ""
  var found = false
  var prec = 0
  while prec <= 16 {
    let candidate = value.format_number(conversion: "e", precision: prec)?
    match candidate.parse_float() {
      Ok(parsed) => {
        if parsed == value {
          chosen = candidate
          found = true
          break
        }
      }
      Err(_) => ()
    }
    prec += 1
  }
  if !found {
    return Err(error.failure(ERR_FLOAT))
  }
  let es = chosen.find("e")
  if es == null {
    return Err(error.failure(ERR_FLOAT))
  }
  let epos = es ?? 0
  var exp_text = chosen.byte_slice(epos + 1)
  var exp_negative = false
  if exp_text.starts_with("-") {
    exp_negative = true
    exp_text = exp_text.byte_slice(1)
  } else if exp_text.starts_with("+") {
    exp_text = exp_text.byte_slice(1)
  }
  var exp_magnitude = 0
  for ch in exp_text {
    exp_magnitude = exp_magnitude * 10 + ((ch.ord() ?? 48) - 48)
  }
  let exponent = if exp_negative { -exp_magnitude } else { exp_magnitude }
  var mantissa = chosen.byte_slice(0, epos)
  if mantissa.starts_with("-") {
    mantissa = mantissa.byte_slice(1)
  }
  var digits = mantissa
  if let dot_index = mantissa.find(".") {
    digits = mantissa.byte_slice(0, dot_index) + mantissa.byte_slice(dot_index + 1)
  }
  while digits.byte_len() > 1 and digits.ends_with("0") {
    digits = digits.byte_slice(0, digits.byte_len() - 1)
  }
  let sign = if negative { "-" } else { "" }
  if exponent >= -4 and exponent < 16 {
    if exponent >= 0 {
      let whole = exponent + 1
      if digits.byte_len() > whole {
        return Ok(sign + digits.byte_slice(0, whole) + "." + digits.byte_slice(whole))
      }
      var zeros = whole - digits.byte_len()
      var tail = ""
      while zeros > 0 {
        tail += "0"
        zeros -= 1
      }
      return Ok(sign + digits + tail + ".0")
    }
    var zeros = -exponent - 1
    var prefix = ""
    while zeros > 0 {
      prefix += "0"
      zeros -= 1
    }
    return Ok(sign + "0." + prefix + digits)
  }
  var mant = digits.byte_slice(0, 1)
  if digits.byte_len() > 1 {
    mant = mant + "." + digits.byte_slice(1)
  }
  let abs_exp = if exponent < 0 { -exponent } else { exponent }
  var exp_digits = f"{abs_exp}"
  if abs_exp < 10 {
    exp_digits = "0" + exp_digits
  }
  let exp_sign = if exponent < 0 { "-" } else { "+" }
  Ok(sign + mant + "e" + exp_sign + exp_digits)
}

pure jtojson(doc: JDoc, index: Int) -> Result[Str, Error] {
  let node = jnode(doc, index)
  if node.kind == 0 {
    return Ok("null")
  }
  if node.kind == 1 {
    if node.flag {
      return Ok("true")
    }
    return Ok("false")
  }
  if node.kind == 2 {
    return Ok(f"{node.int_val}")
  }
  if node.kind == 3 {
    return Ok(py_float_repr(node.float_val)?)
  }
  if node.kind == 4 {
    return Ok(json_string(node.str_val))
  }
  if node.kind == 5 {
    var out = "["
    var first = true
    for child in node.items {
      if !first {
        out += ", "
      }
      first = false
      out += jtojson(doc, child)?
    }
    return Ok(out + "]")
  }
  var out = "{"
  var first = true
  for entry in node.entries {
    if !first {
      out += ", "
    }
    first = false
    out += json_string(entry.key) + ": " + jtojson(doc, entry.node)?
  }
  Ok(out + "}")
}

pure esc(value: Str) -> Str {
  value.replace("<|", with: "< |").replace("<image>", with: "< image>").replace("<video>", with: "< video>")
}

pure esc_header(value: Str) -> Str {
  esc(value).replace("\r", with: " ").replace("\n", with: " ")
}

pure esc_attr(value: Str) -> Str {
  esc_header(value)
    .replace("&", with: "&amp;")
    .replace("\"", with: "&quot;")
    .replace("'", with: "&#39;")
    .replace("<", with: "&lt;")
    .replace(">", with: "&gt;")
}

pure render_parts(parts: List[ContentPart]) -> Str {
  var out = ""
  for part in parts {
    let kind = part.type ?? ""
    if kind == "image" or kind == "input_image" or kind == "image_url" {
      out += "<|patch|>"
    } else if kind == "video" or kind == "input_video" or kind == "video_url" {
      out += "<|video|>"
    } else if kind == "text" or kind == "input_text" or kind == "output_text" {
      out += esc(part.text ?? "")
    }
  }
  out
}

pure render_content(content: MessageContent) -> Str {
  if content is Str {
    return esc(content)
  }
  render_parts(content)
}

pure render_atem(name: Str, arguments: Str?) -> Result[Str, Error] {
  let raw = arguments ?? ""
  if arguments == null {
    return Err(error.failure(ERR_ARGUMENTS))
  }
  let parsed = match parse_json(raw) {
    Err(_) => {
      return Err(error.failure(ERR_ARGUMENTS))
    }
    Ok(value) => value
  }
  let root = jnode(parsed.doc, parsed.root)
  if root.kind != 6 {
    return Err(error.failure(ERR_ARGUMENTS))
  }
  var out = "<atem:function_calls>\n<atem:invoke name=\"" + esc_attr(name) + "\">\n"
  for entry in root.entries {
    out += "<atem:parameter name=\"" + esc_attr(entry.key) + "\">"
    let value = jnode(parsed.doc, entry.node)
    if value.kind == 1 {
      if value.flag {
        out += "true"
      } else {
        out += "false"
      }
    } else if value.kind == 0 {
      out += "null"
    } else if value.kind == 5 or value.kind == 6 {
      out += esc(jtojson(parsed.doc, entry.node)?)
    } else if value.kind == 4 {
      out += esc(value.str_val)
    } else if value.kind == 2 {
      out += f"{value.int_val}"
    } else if value.kind == 3 {
      out += esc(py_float_repr(value.float_val)?)
    }
    out += "</atem:parameter>\n"
  }
  Ok(out + "</atem:invoke>\n</atem:function_calls>")
}

pure fn_line(name: Str, description: Str?, parameters: Str?, deferred: Bool, mode: Str) -> Result[Str, Error] {
  let desc = description ?? ""
  if deferred {
    let rendered_desc = (if mode == "tool_name_only" { "" } else { desc + " " }) + "[deferred: use tool_search to load full schema]"
    return Ok("\n{\"name\": " + esc(json_string(name)) + ", \"description\": " + esc(json_string(rendered_desc)) + ", \"defer_loading\": true}")
  }
  var schema = EMPTY_SCHEMA
  if let raw = parameters {
    let parsed = parse_json(raw)?
    let root_node = jnode(parsed.doc, parsed.root)
    if !jfalsy(root_node) {
      if root_node.kind == 6 {
        if jmember(parsed.doc, parsed.root, "additionalProperties") == null {
          let full = jtojson(parsed.doc, parsed.root)?
          schema = full.byte_slice(0, full.byte_len() - 1) + ", \"additionalProperties\": false}"
        } else {
          schema = jtojson(parsed.doc, parsed.root)?
        }
      } else {
        schema = jtojson(parsed.doc, parsed.root)?
      }
    }
  }
  Ok("\n{\"name\": " + esc(json_string(name)) + ", \"description\": " + esc(json_string(desc)) + ", \"parameters\": " + esc(schema) + "}")
}

pure render_tool_defs(tools: List[Tool], mode: Str) -> Result[Str, Error] {
  var meta = ""
  var fns = ""
  var loose = false
  for tool in tools {
    let is_namespace = tool.type != null and (tool.type ?? "") == "namespace"
    if is_namespace {
      let ns_deferred = tool.defer_loading ?? false
      var ns_desc = tool.description ?? ""
      let members = tool.tools ?? []
      var flag_t = false
      var flag_f = false
      for member in members {
        if let flag = member.defer_loading {
          if flag {
            flag_t = true
          } else {
            flag_f = true
          }
        } else {
          flag_t = true
        }
      }
      if ns_deferred {
        if mode == "tool_name_only" {
          ns_desc = "[deferred: use tool_search to load descriptions and schemas]"
        } else {
          ns_desc = (if ns_desc != "" { ns_desc + " " } else { "" }) + "[deferred: use tool_search to discover functions]"
        }
      }
      meta += "\n{\"name\": " + esc(json_string(tool.name)) + ", \"description\": " + esc(json_string(ns_desc))
      if ns_deferred {
        meta += ", \"has_deferred_functions\": true}"
      } else {
        meta += "}"
      }
      for member in members {
        let explicit_false = member.defer_loading != null and (member.defer_loading ?? true) == false
        let eager = flag_t and flag_f and explicit_false
        if !ns_deferred or eager or mode == "tool_name_only" {
          let deferred_arg = if ns_deferred { !eager } else { member.defer_loading ?? false }
          fns += fn_line(tool.name + "." + member.name, member.description, member.parameters, deferred_arg, mode)?
        }
      }
    } else {
      if !loose {
        meta += "\n{\"name\": \"\", \"description\": \"\"}"
        loose = true
      }
      fns += fn_line(tool.name, tool.description, tool.parameters, tool.defer_loading ?? false, mode)?
    }
  }
  Ok(TOOLS_HEADER + "// Tool metadata" + meta + "\n// Function schemas" + fns + "\n\n" + TOOLS_FOOTER)
}

pure sort_strings(items: List[Str]) -> List[Str] {
  var out: List[Str] = []
  for item in items {
    var placed = false
    var next: List[Str] = []
    for existing in out {
      if !placed and item < existing {
        next += [item]
        placed = true
      }
      next += [existing]
    }
    if !placed {
      next += [item]
    }
    out = next
  }
  out
}

pure render_valid_recipients(tools: List[Tool]) -> Str {
  var recipients: List[Str] = ["\"self\"", "\"commentary\""]
  var out = RECIPIENTS_HEADER
  if tools.len() > 0 {
    var names: List[Str] = []
    var has_first = false
    for tool in tools {
      let is_namespace = tool.type != null and (tool.type ?? "") == "namespace"
      if is_namespace {
        names += [tool.name + ".*"]
      } else if !has_first {
        has_first = true
        names += ["[func_name] (e.g., " + tool.name + ")"]
      }
    }
    var unique: List[Str] = []
    for name in names {
      if !(name in unique) {
        unique += [name]
      }
    }
    for name in sort_strings(unique) {
      recipients += ["\"" + esc_header(name) + "\""]
    }
    out += RECIPIENTS_TOOL_LINE
  }
  recipients += ["\"user\""]
  out += RECIPIENTS_USER
  out + "\n# Valid recipients: " + recipients.join(", ") + "."
}

pure replace_effort_phrases(text: Str) -> Str {
  text.replace("Reasoning effort", with: "Reasoning strength")
    .replace("Reasoning Effort", with: "Reasoning Strength")
    .replace("reasoning effort", with: "reasoning strength")
    .replace("REASONING EFFORT", with: "REASONING STRENGTH")
}

pure effort_value(effort: Str) -> Result[Int, Error] {
  if effort == "low" {
    return Ok(8)
  }
  if effort == "medium" {
    return Ok(32)
  }
  if effort == "high" {
    return Ok(256)
  }
  if effort == "xhigh" {
    return Ok(512)
  }
  Err(error.failure(EFFORT_PREFIX + effort + EFFORT_SUFFIX))
}

pure response_schema(raw: Str?) -> Result[Str?, Error] {
  if let text = raw {
    let parsed = parse_json(text)?
    let root = jnode(parsed.doc, parsed.root)
    if root.kind == 6 {
      let type_index = jmember(parsed.doc, parsed.root, "type")
      if type_index != null {
        let type_node = jnode(parsed.doc, type_index ?? 0)
        if type_node.kind == 4 and type_node.str_val == "json_schema" {
          let rf_index = jmember(parsed.doc, parsed.root, "json_schema")
          if rf_index != null {
            let rf_node = jnode(parsed.doc, rf_index ?? 0)
            if rf_node.kind == 6 {
              let schema_index = jmember(parsed.doc, rf_index ?? 0, "schema")
              if schema_index != null {
                let schema_node = jnode(parsed.doc, schema_index ?? 0)
                if schema_node.kind == 6 {
                  return Ok(esc(jtojson(parsed.doc, schema_index ?? 0)?))
                }
              }
            }
          }
        }
      }
    }
  }
  Ok(null)
}

## Render messages under the pinned Glimmer chat template.
export pure render_chat(messages: List[Message], options: TemplateOptions) -> Result[Str, Error] {
  if messages.len() == 0 {
    return Err(error.failure(ERR_EMPTY))
  }
  let raw_effort = options.reasoning_effort ?? ""
  let effort = if raw_effort == "" { "xhigh" } else { raw_effort }
  let effort_num = effort_value(effort)?
  let mode = options.deferred_render_mode ?? "tool_name_and_description"
  let cutoff = options.cutoff_date ?? "2026-02-28"
  let tools = options.tools ?? []
  let generation = options.add_generation_prompt ?? false
  let response_part = response_schema(options.response_format)?

  var instructions: Str? = null
  var rest_start = 0
  if messages.len() > 0 {
    let first = messages.get(0)?
    if first.role == "system" or first.role == "developer" {
      var rendered = ""
      if let content = first.content {
        rendered = render_content(content)
      }
      instructions = replace_effort_phrases(rendered)
      rest_start = 1
    }
  }

  var parts: List[Str] = ["You are an open source large language model trained by Meta Superintelligence Labs", "Knowledge cutoff: " + cutoff + "."]
  let current = options.current_date ?? ""
  if current != "" {
    parts += ["Current date: " + current + "."]
  }
  if let text = instructions {
    if text != "" {
      parts += [text]
    }
  }
  if tools.len() > 0 {
    parts += [render_tool_defs(tools, mode)?.trim()]
  }
  if let schema = response_part {
    parts += ["In your final response to the user's latest message the output must adhere to the following json schema: " + schema]
  }
  var instructions_lower = ""
  if let text = instructions {
    instructions_lower = text.lower()
  }
  if "reasoning strength:" not in instructions_lower {
    parts += ["Reasoning strength: " + f"{effort_num}" + "."]
  }
  parts += [render_valid_recipients(tools).trim()]

  var out = BOS_TOKEN + "<|start|>system<|message|>" + parts.join("\n\n") + "<|eot|>"
  var index = rest_start
  while index < messages.len() {
    let message = messages.get(index)?
    let role = message.role
    var end_token = "<|eot|>"
    if index + 1 < messages.len() {
      let next = messages.get(index + 1)?
      if next.role == role {
        end_token = "<|eom|>"
      }
    }
    if role == "system" or role == "developer" {
      out += "<|start|>" + role + "<|message|>"
      if let content = message.content {
        out += render_content(content)
      }
      out += "<|eot|>"
    } else if role == "user" {
      out += "<|start|>user<|message|>"
      if (message.render_timestamp ?? false) and (message.timestamp ?? "") != "" {
        out += "[" + esc_header(message.timestamp ?? "") + "] "
      }
      if let content = message.content {
        out += render_content(content)
      }
      out += "<|eot|>"
    } else if role == "tool" {
      var tname = message.name ?? ""
      let tcid = message.tool_call_id
      if tname == "" {
        tname = if (tcid ?? "") != "" { tcid ?? "" } else { "" }
        if tcid != null {
          let wanted = tcid ?? ""
          var scan = 0
          while scan < messages.len() {
            let candidate = messages.get(scan)?
            if let calls = candidate.tool_calls {
              if calls.len() > 0 {
                for call in calls {
                  if call.id != null {
                    if (call.id ?? "") == wanted {
                      tname = call.function.name
                    }
                  }
                }
              }
            }
            scan += 1
          }
        }
      }
      if tname == "" {
        return Err(error.failure(ERR_TOOL_NAME))
      }
      out += "<|start|>tool " + esc_header(tname) + "<|message|><tool_output name=\"" + esc_attr(tname) + "\">\n"
      if let content = message.content {
        out += render_content(content)
      }
      out += "\n</tool_output><|eot|>"
    } else if role == "assistant" {
      let rc = message.reasoning_content ?? ""
      let r = message.reasoning ?? ""
      var reasoning = ""
      if rc != "" {
        reasoning = rc
      } else if r != "" {
        reasoning = r
      }
      if reasoning != "" {
        out += "<|start|>assistant to=self<|message|>" + esc(reasoning) + "<|eom|>"
      }
      var body = ""
      if let content = message.content {
        body = render_content(content)
      }
      let calls = message.tool_calls ?? []
      if calls.len() > 0 {
        if body != "" {
          out += "<|start|>assistant to=commentary<|message|>" + body + "<|eom|>"
        }
        var call_index = 0
        while call_index < calls.len() {
          let call = calls.get(call_index)?
          out += "<|start|>assistant to=" + esc_header(call.function.name) + "<|message|>"
          out += render_atem(call.function.name, call.function.arguments)?
          if call_index + 1 == calls.len() {
            out += end_token
          } else {
            out += "<|eom|>"
          }
          call_index += 1
        }
      } else if body != "" or reasoning == "" {
        let recipient = if (message.recipient ?? "") != "" { message.recipient ?? "user" } else { "user" }
        var end_turn = false
        if recipient == "user" {
          end_turn = true
        } else if recipient == "self" or recipient == "commentary" {
          end_turn = false
        } else if message.end_turn != null {
          end_turn = message.end_turn ?? false
        }
        out += "<|start|>assistant to=" + esc_header(recipient) + "<|message|>" + body
        if end_turn {
          out += "<|eot|>"
        } else {
          out += "<|eom|>"
        }
      }
    }
    index += 1
  }
  if generation {
    out += "<|start|>assistant"
  }
  Ok(out)
}
