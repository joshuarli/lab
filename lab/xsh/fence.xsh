##! Extract a program from the first complete Markdown fence.

const FENCE = rx"(?s)```([^\n`]*)\n(.*?)```"

pure blocks(reply: Str) -> List[Str] {
  [FENCE.captures(found.text)[2] for found in FENCE.find(reply)]
}

## Return the first fenced program, or the whole reply, trimmed.
export pure extract(reply: Str) -> Str {
  let found = blocks(reply)
  if found.is_empty() { reply.trim() } else { found[0].trim() }
}
