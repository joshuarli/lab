type Cursor = {index: Int, text: Str}
pure advance(state: Cursor) -> Cursor {
  var s = state
  let old = s
  s.index += 1
  assert old.index == state.index
  s
}
let old = Cursor(index: 4, text: "abc")
let next = advance(old)
print $old.index $next.index $old.text $next.text
