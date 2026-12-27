##! Combined B native coverage qualification, independent Int and prepared-tag controls.
use tag_alpha
use tag_beta
## Rounds value up to a power of two.
export pure align_up(value: Int, align: Int) -> Int {
  if align <= 1 { value } else { (value + align - 1).word_and(0 - align) }
}

const block_scoped_variable = 2
const enum_flag = 384
type Outcome = {code: Str, message: Str}

pure conflict_message(flags: Int, includes: Int, name: Str) -> Outcome {
  var code = "TS2300"
  var message = f"Duplicate identifier '{name}'."
  if flags.bit_and(block_scoped_variable) != 0 {
    code = "TS2451"
    message = f"Cannot redeclare block-scoped variable '{name}'."
  }
  if flags.bit_and(enum_flag) != 0 or includes.bit_and(enum_flag) != 0 {
    code = "TS2567"
    message = "Enum declarations can only merge with namespace or other enum declarations."
  }
  Outcome(code:, message:)
}

pure fn_bit_and(a: Int, b: Int) -> Int { a.bit_and(b) }
pure fn_bit_or(a: Int, b: Int) -> Int { a.bit_or(b) }
pure fn_clear_bits(a: Int, b: Int) -> Int { a.clear_bits(b) }
pure fn_word_and(a: Int, b: Int) -> Int { a.word_and(b) }
pure fn_word_or(a: Int, b: Int) -> Int { a.word_or(b) }
pure fn_word_xor(a: Int, b: Int) -> Int { a.word_xor(b) }
pure fn_word_shl(a: Int, b: Int) -> Int { a.word_shl(b) }
pure fn_word_shr(a: Int, b: Int) -> Int { a.word_shr(b) }
pure fn_word_sar(a: Int, b: Int) -> Int { a.word_sar(b) }
pure negated(flag: Bool) -> Bool { !flag }
pure guarded(flag: Bool, a: Int, b: Int) -> Bool { flag and !(a.word_shl(b) == 0) }
pure receiver_first(a: Int, b: Int) -> Int { (a / 0).word_shl(b + 9223372036854775807) }
pure argument_first_before_shift(a: Int, b: Int) -> Int { a.word_shl(b + 9223372036854775807) }

enum Wire: Str { WireReady = "ready-v1", WireHeld = "held-v1" }
enum Payload { Item(Int) }
type Tagged = {state: tag_alpha.Alpha, extra: Int}
type Narrow = {state: tag_alpha.Alpha}
const ALPHA_READY: tag_alpha.Alpha = tag_alpha.Ready
const ALPHA_HELD: tag_alpha.Alpha = tag_alpha.Held
const BETA_READY: tag_beta.Beta = tag_beta.Ready
const WIRE_READY: Wire = .WireReady
const STATES: List[tag_alpha.Alpha] = [ALPHA_READY, ALPHA_HELD]
const TAGGED: Tagged = Tagged(state: ALPHA_READY, extra: 41)
const PAYLOAD_ITEM: Payload = .Item(7)

pure prepared_alpha() -> tag_alpha.Alpha { ALPHA_READY }
pure prepared_beta() -> tag_beta.Beta { BETA_READY }
pure prepared_wire() -> Wire { WIRE_READY }
pure prepared_compare(state: tag_alpha.Alpha) -> Bool { state == ALPHA_READY }
pure prepared_choice(state: Bool) -> tag_alpha.Alpha { if state { ALPHA_READY } else { ALPHA_HELD } }
pure prepared_match() -> Int { match ALPHA_READY { tag_alpha.Ready => 1, tag_alpha.Held => 2 } }
pure prepared_after_increment(number: Int) -> tag_alpha.Alpha { if number + 1 > 0 { ALPHA_READY } else { ALPHA_HELD } }
pure prepared_default(state: tag_alpha.Alpha = ALPHA_HELD) -> tag_alpha.Alpha { state }
pure prepared_list(index: Int) -> tag_alpha.Alpha { STATES[index] }
pure prepared_record() -> Tagged { TAGGED }
pure prepared_payload() -> Payload { PAYLOAD_ITEM }
pure dynamic_payload(number: Int) -> Payload { .Item(number) }


# One merged output section: input sections with equal name, flags, type and entry size.
type Group = {name: Str, kind: Int, flags: Int, entry_size: Int, align: Int, size: Int}

# One merged input section: its group, where each entry starts, and which entry each one is.
type Split = {group: Int, starts: List[Int], entries: List[Int]}
type Entries = {
  groups: List[Group],
  splits: List[Map[Int, Split]],
  data: List[Bytes],
  group_of: List[Int],
  align: List[Int],
  members: List[List[Int]],
  near: List[Bool],
}
pure earlier(found: Entries, a: Int, b: Int) -> Bool {
  let first = found.data[a]
  let second = found.data[b]
  if first.len() != second.len() { return first.len() < second.len() }
  let compared = first.compare(second)
  if compared.equal { return false }
  compared.left < compared.right
}

pure sort_run(found: Entries, items: List[Int]) -> List[Int] {
  var out = items
  if out.len() < 2 { return out }
  for index in range(1, out.len()) {
    let item = out[index]
    var at = index
    while at > 0 and earlier(found, item, out[at - 1]) {
      out[at] = out[at - 1]
      at -= 1
    }
    out[at] = item
  }
  out
}

# The entries of one shard in the donor's deterministic bucket order: the wrapped end of the circular shard first,
# then each contiguous run sorted by length and bytes.
pure shard_order(found: Entries, table: List[Int], shard: Int, shard_size: Int) -> List[Int] {
  let begin = shard * shard_size
  var end = begin + shard_size
  var head: List[Int] = []
  while end > begin and table[end - 1] >= 0 {
    end -= 1
    head += [table[end]]
  }
  var result: List[Int] = []
  var pending = head
  var at = begin
  while at < end {
    while at < end and table[at] >= 0 {
      pending += [table[at]]
      at += 1
    }
    result += sort_run(found, pending)
    pending = []
    while at < end and table[at] < 0 { at += 1 }
  }
  if !pending.is_empty() { result += sort_run(found, pending) }
  result
}

type BytesComparison = {equal: Bool, byte: Int, line: Int, left: Int, right: Int}
type BytesProbe = {length: Int, empty: Bool, octet: Int}

pure bytes_cmp(left: Bytes, right: Bytes) -> BytesComparison {
  left.compare(right)
}
pure bytes_probe(data: Bytes, index: Int) -> BytesProbe {
  BytesProbe(length: data.len(), empty: data.is_empty(), octet: data.byte_at(index) ?? -1)
}
pure bytes_literal_cmp() -> BytesComparison {
  b"\x00\xff".compare(b"\x00\x7f")
}
const bytes_prepared_constant = b"abc\nxyz"
pure bytes_prepared_cmp(right: Bytes) -> BytesComparison {
  bytes_prepared_constant.compare(right)
}
pure bytes_identity(data: Bytes) -> Bytes { data }

proc bytes_print_cmp(label: Str, c: BytesComparison) {
  print f"{label}:{c.equal}:{c.byte}:{c.line}:{c.left}:{c.right}"
}
proc bytes_print_probe(label: Str, p: BytesProbe) {
  print f"{label}:{p.length}:{p.empty}:{p.octet}"
}
proc run_bytes_controls(mode: Str) {
  let found = Entries(groups: [], splits: [], data: [b"\xff", b"\x00", b"", b"\n", b"\x80", b"a", b"a"], group_of: [], align: [], members: [], near: [])
  if mode == "bytes-fault" {
    print f"{earlier(found, 0, 99)}"
    return
  }
  bytes_print_cmp("equal", bytes_cmp(b"", b""))
  bytes_print_cmp("newline", bytes_cmp(b"abc\nxyz", b"abc\nxqz"))
  bytes_print_cmp("prefix", bytes_cmp(b"abc", b"abcd"))
  bytes_print_cmp("reverse-prefix", bytes_cmp(b"abcd", b"abc"))
  bytes_print_cmp("prepared", bytes_prepared_cmp(b"abc\nxqz"))
  bytes_print_cmp("literal", bytes_literal_cmp())
  bytes_print_probe("min", bytes_probe(b"\xff\x00", (-9223372036854775807 - 1)))
  bytes_print_probe("negative", bytes_probe(b"\xff\x00", -1))
  bytes_print_probe("index0", bytes_probe(b"\xff\x00", 0))
  bytes_print_probe("last", bytes_probe(b"\xff\x00", 1))
  bytes_print_probe("past", bytes_probe(b"\xff\x00", 2))
  bytes_print_probe("max", bytes_probe(b"\xff\x00", 9223372036854775807))
  bytes_print_probe("empty", bytes_probe(b"", 0))
  let backing = b"X\xff\x00Y"
  let view = backing.slice(1, length: 2)
  let retained = bytes_identity(view)
  bytes_print_cmp("view", bytes_cmp(view, b"\xff\x00"))
  bytes_print_probe("view-index", bytes_probe(view, 1))
  bytes_print_cmp("alias", bytes_cmp(retained, view))
  bytes_print_cmp("backing", bytes_cmp(backing, b"X\xff\x00Y"))
  print f"length-order:{earlier(found, 2, 0)}"
  print f"byte-order:{earlier(found, 1, 0)}"
  print f"stable-equal:{earlier(found, 5, 6)}"
  for i in sort_run(found, [0, 6, 5, 3, 2, 1, 4]) { print f"sort:{i}" }
  for i in shard_order(found, [-1, 3, 0, -1, 6, 5, 2, 1], 0, 8) { print f"shard:{i}" }
}


# Test-only non-scalar dispatch wrappers. Keep qualified function bodies unchanged.
type IntDispatchWitness = {value: Int}
type BoolDispatchWitness = {value: Bool}
pure bit_dispatch_int(which: Int, a: Int, b: Int) -> IntDispatchWitness {
  let value = if which == 0 { fn_bit_and(a, b) } else if which == 1 { fn_bit_or(a, b) } else if which == 2 { fn_clear_bits(a, b) } else if which == 3 { fn_word_and(a, b) } else if which == 4 { fn_word_or(a, b) } else if which == 5 { fn_word_xor(a, b) } else if which == 6 { fn_word_shl(a, b) } else if which == 7 { fn_word_shr(a, b) } else if which == 8 { fn_word_sar(a, b) } else if which == 9 { align_up(a, b) } else if which == 10 { receiver_first(a, b) } else { argument_first_before_shift(a, b) }
  IntDispatchWitness(value:)
}
pure bit_dispatch_bool(which: Int, flag: Bool, a: Int, b: Int) -> BoolDispatchWitness {
  let value = if which == 0 { negated(flag) } else { guarded(flag, a, b) }
  BoolDispatchWitness(value:)
}

if args[0] == "bit-success" {
  let dispatch_bias = args[0].byte_len() - 11
  assert bit_dispatch_int(0 + dispatch_bias, 0, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 0, 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 0, 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 0, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 0, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 0, 255) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 0, 9223372036854775807) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 1, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 1, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(0 + dispatch_bias, 1, 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 1, 7) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(0 + dispatch_bias, 1, 63) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(0 + dispatch_bias, 1, 255) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(0 + dispatch_bias, 1, 9223372036854775807) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(0 + dispatch_bias, 2, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 2, 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 2, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(0 + dispatch_bias, 2, 7) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(0 + dispatch_bias, 2, 63) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(0 + dispatch_bias, 2, 255) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(0 + dispatch_bias, 2, 9223372036854775807) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(0 + dispatch_bias, 7, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 7, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(0 + dispatch_bias, 7, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(0 + dispatch_bias, 7, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(0 + dispatch_bias, 7, 63) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(0 + dispatch_bias, 7, 255) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(0 + dispatch_bias, 7, 9223372036854775807) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(0 + dispatch_bias, 63, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 63, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(0 + dispatch_bias, 63, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(0 + dispatch_bias, 63, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(0 + dispatch_bias, 63, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(0 + dispatch_bias, 63, 255) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(0 + dispatch_bias, 63, 9223372036854775807) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(0 + dispatch_bias, 255, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 255, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(0 + dispatch_bias, 255, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(0 + dispatch_bias, 255, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(0 + dispatch_bias, 255, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(0 + dispatch_bias, 255, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(0 + dispatch_bias, 255, 9223372036854775807) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(0 + dispatch_bias, 9223372036854775807, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(0 + dispatch_bias, 9223372036854775807, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(0 + dispatch_bias, 9223372036854775807, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(0 + dispatch_bias, 9223372036854775807, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(0 + dispatch_bias, 9223372036854775807, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(0 + dispatch_bias, 9223372036854775807, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(0 + dispatch_bias, 9223372036854775807, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(1 + dispatch_bias, 0, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(1 + dispatch_bias, 0, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(1 + dispatch_bias, 0, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(1 + dispatch_bias, 0, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(1 + dispatch_bias, 0, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(1 + dispatch_bias, 0, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(1 + dispatch_bias, 0, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(1 + dispatch_bias, 1, 0) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(1 + dispatch_bias, 1, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(1 + dispatch_bias, 1, 2) == IntDispatchWitness(value: 3)
  assert bit_dispatch_int(1 + dispatch_bias, 1, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(1 + dispatch_bias, 1, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(1 + dispatch_bias, 1, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(1 + dispatch_bias, 1, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(1 + dispatch_bias, 2, 0) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(1 + dispatch_bias, 2, 1) == IntDispatchWitness(value: 3)
  assert bit_dispatch_int(1 + dispatch_bias, 2, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(1 + dispatch_bias, 2, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(1 + dispatch_bias, 2, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(1 + dispatch_bias, 2, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(1 + dispatch_bias, 2, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(1 + dispatch_bias, 7, 0) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(1 + dispatch_bias, 7, 1) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(1 + dispatch_bias, 7, 2) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(1 + dispatch_bias, 7, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(1 + dispatch_bias, 7, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(1 + dispatch_bias, 7, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(1 + dispatch_bias, 7, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(1 + dispatch_bias, 63, 0) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(1 + dispatch_bias, 63, 1) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(1 + dispatch_bias, 63, 2) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(1 + dispatch_bias, 63, 7) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(1 + dispatch_bias, 63, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(1 + dispatch_bias, 63, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(1 + dispatch_bias, 63, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(1 + dispatch_bias, 255, 0) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(1 + dispatch_bias, 255, 1) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(1 + dispatch_bias, 255, 2) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(1 + dispatch_bias, 255, 7) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(1 + dispatch_bias, 255, 63) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(1 + dispatch_bias, 255, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(1 + dispatch_bias, 255, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(1 + dispatch_bias, 9223372036854775807, 0) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(1 + dispatch_bias, 9223372036854775807, 1) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(1 + dispatch_bias, 9223372036854775807, 2) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(1 + dispatch_bias, 9223372036854775807, 7) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(1 + dispatch_bias, 9223372036854775807, 63) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(1 + dispatch_bias, 9223372036854775807, 255) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(1 + dispatch_bias, 9223372036854775807, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(2 + dispatch_bias, 0, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 0, 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 0, 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 0, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 0, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 0, 255) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 0, 9223372036854775807) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 1, 0) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(2 + dispatch_bias, 1, 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 1, 2) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(2 + dispatch_bias, 1, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 1, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 1, 255) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 1, 9223372036854775807) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 2, 0) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(2 + dispatch_bias, 2, 1) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(2 + dispatch_bias, 2, 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 2, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 2, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 2, 255) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 2, 9223372036854775807) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 7, 0) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(2 + dispatch_bias, 7, 1) == IntDispatchWitness(value: 6)
  assert bit_dispatch_int(2 + dispatch_bias, 7, 2) == IntDispatchWitness(value: 5)
  assert bit_dispatch_int(2 + dispatch_bias, 7, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 7, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 7, 255) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 7, 9223372036854775807) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 63, 0) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(2 + dispatch_bias, 63, 1) == IntDispatchWitness(value: 62)
  assert bit_dispatch_int(2 + dispatch_bias, 63, 2) == IntDispatchWitness(value: 61)
  assert bit_dispatch_int(2 + dispatch_bias, 63, 7) == IntDispatchWitness(value: 56)
  assert bit_dispatch_int(2 + dispatch_bias, 63, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 63, 255) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 63, 9223372036854775807) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 255, 0) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(2 + dispatch_bias, 255, 1) == IntDispatchWitness(value: 254)
  assert bit_dispatch_int(2 + dispatch_bias, 255, 2) == IntDispatchWitness(value: 253)
  assert bit_dispatch_int(2 + dispatch_bias, 255, 7) == IntDispatchWitness(value: 248)
  assert bit_dispatch_int(2 + dispatch_bias, 255, 63) == IntDispatchWitness(value: 192)
  assert bit_dispatch_int(2 + dispatch_bias, 255, 255) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 255, 9223372036854775807) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(2 + dispatch_bias, 9223372036854775807, 0) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(2 + dispatch_bias, 9223372036854775807, 1) == IntDispatchWitness(value: 9223372036854775806)
  assert bit_dispatch_int(2 + dispatch_bias, 9223372036854775807, 2) == IntDispatchWitness(value: 9223372036854775805)
  assert bit_dispatch_int(2 + dispatch_bias, 9223372036854775807, 7) == IntDispatchWitness(value: 9223372036854775800)
  assert bit_dispatch_int(2 + dispatch_bias, 9223372036854775807, 63) == IntDispatchWitness(value: 9223372036854775744)
  assert bit_dispatch_int(2 + dispatch_bias, 9223372036854775807, 255) == IntDispatchWitness(value: 9223372036854775552)
  assert bit_dispatch_int(2 + dispatch_bias, 9223372036854775807, 9223372036854775807) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 0, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 0, 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 0, 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 0, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 0, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 0, 255) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 0, 9223372036854775807) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 0, (0 - 1)) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 0, (0 - 2)) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 0, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 1, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 1, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(3 + dispatch_bias, 1, 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 1, 7) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(3 + dispatch_bias, 1, 63) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(3 + dispatch_bias, 1, 255) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(3 + dispatch_bias, 1, 9223372036854775807) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(3 + dispatch_bias, 1, (0 - 1)) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(3 + dispatch_bias, 1, (0 - 2)) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 1, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 2, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 2, 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 2, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(3 + dispatch_bias, 2, 7) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(3 + dispatch_bias, 2, 63) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(3 + dispatch_bias, 2, 255) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(3 + dispatch_bias, 2, 9223372036854775807) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(3 + dispatch_bias, 2, (0 - 1)) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(3 + dispatch_bias, 2, (0 - 2)) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(3 + dispatch_bias, 2, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 7, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 7, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(3 + dispatch_bias, 7, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(3 + dispatch_bias, 7, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(3 + dispatch_bias, 7, 63) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(3 + dispatch_bias, 7, 255) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(3 + dispatch_bias, 7, 9223372036854775807) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(3 + dispatch_bias, 7, (0 - 1)) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(3 + dispatch_bias, 7, (0 - 2)) == IntDispatchWitness(value: 6)
  assert bit_dispatch_int(3 + dispatch_bias, 7, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 63, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 63, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(3 + dispatch_bias, 63, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(3 + dispatch_bias, 63, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(3 + dispatch_bias, 63, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(3 + dispatch_bias, 63, 255) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(3 + dispatch_bias, 63, 9223372036854775807) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(3 + dispatch_bias, 63, (0 - 1)) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(3 + dispatch_bias, 63, (0 - 2)) == IntDispatchWitness(value: 62)
  assert bit_dispatch_int(3 + dispatch_bias, 63, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 255, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 255, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(3 + dispatch_bias, 255, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(3 + dispatch_bias, 255, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(3 + dispatch_bias, 255, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(3 + dispatch_bias, 255, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(3 + dispatch_bias, 255, 9223372036854775807) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(3 + dispatch_bias, 255, (0 - 1)) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(3 + dispatch_bias, 255, (0 - 2)) == IntDispatchWitness(value: 254)
  assert bit_dispatch_int(3 + dispatch_bias, 255, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 9223372036854775807, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, 9223372036854775807, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(3 + dispatch_bias, 9223372036854775807, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(3 + dispatch_bias, 9223372036854775807, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(3 + dispatch_bias, 9223372036854775807, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(3 + dispatch_bias, 9223372036854775807, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(3 + dispatch_bias, 9223372036854775807, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(3 + dispatch_bias, 9223372036854775807, (0 - 1)) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(3 + dispatch_bias, 9223372036854775807, (0 - 2)) == IntDispatchWitness(value: 9223372036854775806)
  assert bit_dispatch_int(3 + dispatch_bias, 9223372036854775807, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 1), 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 1), 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 1), 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 1), 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 1), 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 1), 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 1), 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 1), (0 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 1), (0 - 2)) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 1), (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 2), 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 2), 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 2), 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 2), 7) == IntDispatchWitness(value: 6)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 2), 63) == IntDispatchWitness(value: 62)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 2), 255) == IntDispatchWitness(value: 254)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 2), 9223372036854775807) == IntDispatchWitness(value: 9223372036854775806)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 2), (0 - 1)) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 2), (0 - 2)) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 2), (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 9223372036854775807 - 1), 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 9223372036854775807 - 1), 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 9223372036854775807 - 1), 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 9223372036854775807 - 1), 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 9223372036854775807 - 1), 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 9223372036854775807 - 1), 255) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 9223372036854775807 - 1), 9223372036854775807) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 9223372036854775807 - 1), (0 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 9223372036854775807 - 1), (0 - 2)) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(3 + dispatch_bias, (0 - 9223372036854775807 - 1), (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, 0, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(4 + dispatch_bias, 0, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(4 + dispatch_bias, 0, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(4 + dispatch_bias, 0, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(4 + dispatch_bias, 0, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(4 + dispatch_bias, 0, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(4 + dispatch_bias, 0, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(4 + dispatch_bias, 0, (0 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, 0, (0 - 2)) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(4 + dispatch_bias, 0, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, 1, 0) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(4 + dispatch_bias, 1, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(4 + dispatch_bias, 1, 2) == IntDispatchWitness(value: 3)
  assert bit_dispatch_int(4 + dispatch_bias, 1, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(4 + dispatch_bias, 1, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(4 + dispatch_bias, 1, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(4 + dispatch_bias, 1, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(4 + dispatch_bias, 1, (0 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, 1, (0 - 2)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, 1, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775807))
  assert bit_dispatch_int(4 + dispatch_bias, 2, 0) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(4 + dispatch_bias, 2, 1) == IntDispatchWitness(value: 3)
  assert bit_dispatch_int(4 + dispatch_bias, 2, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(4 + dispatch_bias, 2, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(4 + dispatch_bias, 2, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(4 + dispatch_bias, 2, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(4 + dispatch_bias, 2, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(4 + dispatch_bias, 2, (0 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, 2, (0 - 2)) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(4 + dispatch_bias, 2, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775806))
  assert bit_dispatch_int(4 + dispatch_bias, 7, 0) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(4 + dispatch_bias, 7, 1) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(4 + dispatch_bias, 7, 2) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(4 + dispatch_bias, 7, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(4 + dispatch_bias, 7, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(4 + dispatch_bias, 7, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(4 + dispatch_bias, 7, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(4 + dispatch_bias, 7, (0 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, 7, (0 - 2)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, 7, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775801))
  assert bit_dispatch_int(4 + dispatch_bias, 63, 0) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(4 + dispatch_bias, 63, 1) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(4 + dispatch_bias, 63, 2) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(4 + dispatch_bias, 63, 7) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(4 + dispatch_bias, 63, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(4 + dispatch_bias, 63, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(4 + dispatch_bias, 63, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(4 + dispatch_bias, 63, (0 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, 63, (0 - 2)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, 63, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775745))
  assert bit_dispatch_int(4 + dispatch_bias, 255, 0) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(4 + dispatch_bias, 255, 1) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(4 + dispatch_bias, 255, 2) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(4 + dispatch_bias, 255, 7) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(4 + dispatch_bias, 255, 63) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(4 + dispatch_bias, 255, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(4 + dispatch_bias, 255, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(4 + dispatch_bias, 255, (0 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, 255, (0 - 2)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, 255, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775553))
  assert bit_dispatch_int(4 + dispatch_bias, 9223372036854775807, 0) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(4 + dispatch_bias, 9223372036854775807, 1) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(4 + dispatch_bias, 9223372036854775807, 2) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(4 + dispatch_bias, 9223372036854775807, 7) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(4 + dispatch_bias, 9223372036854775807, 63) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(4 + dispatch_bias, 9223372036854775807, 255) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(4 + dispatch_bias, 9223372036854775807, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(4 + dispatch_bias, 9223372036854775807, (0 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, 9223372036854775807, (0 - 2)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, 9223372036854775807, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 1), 0) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 1), 1) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 1), 2) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 1), 7) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 1), 63) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 1), 255) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 1), 9223372036854775807) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 1), (0 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 1), (0 - 2)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 1), (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 2), 0) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 2), 1) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 2), 2) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 2), 7) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 2), 63) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 2), 255) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 2), 9223372036854775807) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 2), (0 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 2), (0 - 2)) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 2), (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 9223372036854775807 - 1), 0) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 9223372036854775807 - 1), 1) == IntDispatchWitness(value: (0 - 9223372036854775807))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 9223372036854775807 - 1), 2) == IntDispatchWitness(value: (0 - 9223372036854775806))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 9223372036854775807 - 1), 7) == IntDispatchWitness(value: (0 - 9223372036854775801))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 9223372036854775807 - 1), 63) == IntDispatchWitness(value: (0 - 9223372036854775745))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 9223372036854775807 - 1), 255) == IntDispatchWitness(value: (0 - 9223372036854775553))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 9223372036854775807 - 1), 9223372036854775807) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 9223372036854775807 - 1), (0 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 9223372036854775807 - 1), (0 - 2)) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(4 + dispatch_bias, (0 - 9223372036854775807 - 1), (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(5 + dispatch_bias, 0, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(5 + dispatch_bias, 0, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(5 + dispatch_bias, 0, 2) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(5 + dispatch_bias, 0, 7) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(5 + dispatch_bias, 0, 63) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(5 + dispatch_bias, 0, 255) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(5 + dispatch_bias, 0, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(5 + dispatch_bias, 0, (0 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(5 + dispatch_bias, 0, (0 - 2)) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(5 + dispatch_bias, 0, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(5 + dispatch_bias, 1, 0) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(5 + dispatch_bias, 1, 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(5 + dispatch_bias, 1, 2) == IntDispatchWitness(value: 3)
  assert bit_dispatch_int(5 + dispatch_bias, 1, 7) == IntDispatchWitness(value: 6)
  assert bit_dispatch_int(5 + dispatch_bias, 1, 63) == IntDispatchWitness(value: 62)
  assert bit_dispatch_int(5 + dispatch_bias, 1, 255) == IntDispatchWitness(value: 254)
  assert bit_dispatch_int(5 + dispatch_bias, 1, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775806)
  assert bit_dispatch_int(5 + dispatch_bias, 1, (0 - 1)) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(5 + dispatch_bias, 1, (0 - 2)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(5 + dispatch_bias, 1, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775807))
  assert bit_dispatch_int(5 + dispatch_bias, 2, 0) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(5 + dispatch_bias, 2, 1) == IntDispatchWitness(value: 3)
  assert bit_dispatch_int(5 + dispatch_bias, 2, 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(5 + dispatch_bias, 2, 7) == IntDispatchWitness(value: 5)
  assert bit_dispatch_int(5 + dispatch_bias, 2, 63) == IntDispatchWitness(value: 61)
  assert bit_dispatch_int(5 + dispatch_bias, 2, 255) == IntDispatchWitness(value: 253)
  assert bit_dispatch_int(5 + dispatch_bias, 2, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775805)
  assert bit_dispatch_int(5 + dispatch_bias, 2, (0 - 1)) == IntDispatchWitness(value: (0 - 3))
  assert bit_dispatch_int(5 + dispatch_bias, 2, (0 - 2)) == IntDispatchWitness(value: (0 - 4))
  assert bit_dispatch_int(5 + dispatch_bias, 2, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775806))
  assert bit_dispatch_int(5 + dispatch_bias, 7, 0) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(5 + dispatch_bias, 7, 1) == IntDispatchWitness(value: 6)
  assert bit_dispatch_int(5 + dispatch_bias, 7, 2) == IntDispatchWitness(value: 5)
  assert bit_dispatch_int(5 + dispatch_bias, 7, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(5 + dispatch_bias, 7, 63) == IntDispatchWitness(value: 56)
  assert bit_dispatch_int(5 + dispatch_bias, 7, 255) == IntDispatchWitness(value: 248)
  assert bit_dispatch_int(5 + dispatch_bias, 7, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775800)
  assert bit_dispatch_int(5 + dispatch_bias, 7, (0 - 1)) == IntDispatchWitness(value: (0 - 8))
  assert bit_dispatch_int(5 + dispatch_bias, 7, (0 - 2)) == IntDispatchWitness(value: (0 - 7))
  assert bit_dispatch_int(5 + dispatch_bias, 7, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775801))
  assert bit_dispatch_int(5 + dispatch_bias, 63, 0) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(5 + dispatch_bias, 63, 1) == IntDispatchWitness(value: 62)
  assert bit_dispatch_int(5 + dispatch_bias, 63, 2) == IntDispatchWitness(value: 61)
  assert bit_dispatch_int(5 + dispatch_bias, 63, 7) == IntDispatchWitness(value: 56)
  assert bit_dispatch_int(5 + dispatch_bias, 63, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(5 + dispatch_bias, 63, 255) == IntDispatchWitness(value: 192)
  assert bit_dispatch_int(5 + dispatch_bias, 63, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775744)
  assert bit_dispatch_int(5 + dispatch_bias, 63, (0 - 1)) == IntDispatchWitness(value: (0 - 64))
  assert bit_dispatch_int(5 + dispatch_bias, 63, (0 - 2)) == IntDispatchWitness(value: (0 - 63))
  assert bit_dispatch_int(5 + dispatch_bias, 63, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775745))
  assert bit_dispatch_int(5 + dispatch_bias, 255, 0) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(5 + dispatch_bias, 255, 1) == IntDispatchWitness(value: 254)
  assert bit_dispatch_int(5 + dispatch_bias, 255, 2) == IntDispatchWitness(value: 253)
  assert bit_dispatch_int(5 + dispatch_bias, 255, 7) == IntDispatchWitness(value: 248)
  assert bit_dispatch_int(5 + dispatch_bias, 255, 63) == IntDispatchWitness(value: 192)
  assert bit_dispatch_int(5 + dispatch_bias, 255, 255) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(5 + dispatch_bias, 255, 9223372036854775807) == IntDispatchWitness(value: 9223372036854775552)
  assert bit_dispatch_int(5 + dispatch_bias, 255, (0 - 1)) == IntDispatchWitness(value: (0 - 256))
  assert bit_dispatch_int(5 + dispatch_bias, 255, (0 - 2)) == IntDispatchWitness(value: (0 - 255))
  assert bit_dispatch_int(5 + dispatch_bias, 255, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775553))
  assert bit_dispatch_int(5 + dispatch_bias, 9223372036854775807, 0) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(5 + dispatch_bias, 9223372036854775807, 1) == IntDispatchWitness(value: 9223372036854775806)
  assert bit_dispatch_int(5 + dispatch_bias, 9223372036854775807, 2) == IntDispatchWitness(value: 9223372036854775805)
  assert bit_dispatch_int(5 + dispatch_bias, 9223372036854775807, 7) == IntDispatchWitness(value: 9223372036854775800)
  assert bit_dispatch_int(5 + dispatch_bias, 9223372036854775807, 63) == IntDispatchWitness(value: 9223372036854775744)
  assert bit_dispatch_int(5 + dispatch_bias, 9223372036854775807, 255) == IntDispatchWitness(value: 9223372036854775552)
  assert bit_dispatch_int(5 + dispatch_bias, 9223372036854775807, 9223372036854775807) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(5 + dispatch_bias, 9223372036854775807, (0 - 1)) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(5 + dispatch_bias, 9223372036854775807, (0 - 2)) == IntDispatchWitness(value: (0 - 9223372036854775807))
  assert bit_dispatch_int(5 + dispatch_bias, 9223372036854775807, (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 1), 0) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 1), 1) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 1), 2) == IntDispatchWitness(value: (0 - 3))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 1), 7) == IntDispatchWitness(value: (0 - 8))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 1), 63) == IntDispatchWitness(value: (0 - 64))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 1), 255) == IntDispatchWitness(value: (0 - 256))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 1), 9223372036854775807) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 1), (0 - 1)) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 1), (0 - 2)) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 1), (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 2), 0) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 2), 1) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 2), 2) == IntDispatchWitness(value: (0 - 4))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 2), 7) == IntDispatchWitness(value: (0 - 7))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 2), 63) == IntDispatchWitness(value: (0 - 63))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 2), 255) == IntDispatchWitness(value: (0 - 255))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 2), 9223372036854775807) == IntDispatchWitness(value: (0 - 9223372036854775807))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 2), (0 - 1)) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 2), (0 - 2)) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 2), (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: 9223372036854775806)
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 9223372036854775807 - 1), 0) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 9223372036854775807 - 1), 1) == IntDispatchWitness(value: (0 - 9223372036854775807))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 9223372036854775807 - 1), 2) == IntDispatchWitness(value: (0 - 9223372036854775806))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 9223372036854775807 - 1), 7) == IntDispatchWitness(value: (0 - 9223372036854775801))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 9223372036854775807 - 1), 63) == IntDispatchWitness(value: (0 - 9223372036854775745))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 9223372036854775807 - 1), 255) == IntDispatchWitness(value: (0 - 9223372036854775553))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 9223372036854775807 - 1), 9223372036854775807) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 9223372036854775807 - 1), (0 - 1)) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 9223372036854775807 - 1), (0 - 2)) == IntDispatchWitness(value: 9223372036854775806)
  assert bit_dispatch_int(5 + dispatch_bias, (0 - 9223372036854775807 - 1), (0 - 9223372036854775807 - 1)) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(6 + dispatch_bias, 0, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(6 + dispatch_bias, 0, 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(6 + dispatch_bias, 0, 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(6 + dispatch_bias, 0, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(6 + dispatch_bias, 0, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(6 + dispatch_bias, 1, 0) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(6 + dispatch_bias, 1, 1) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(6 + dispatch_bias, 1, 2) == IntDispatchWitness(value: 4)
  assert bit_dispatch_int(6 + dispatch_bias, 1, 7) == IntDispatchWitness(value: 128)
  assert bit_dispatch_int(6 + dispatch_bias, 1, 63) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(6 + dispatch_bias, 2, 0) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(6 + dispatch_bias, 2, 1) == IntDispatchWitness(value: 4)
  assert bit_dispatch_int(6 + dispatch_bias, 2, 2) == IntDispatchWitness(value: 8)
  assert bit_dispatch_int(6 + dispatch_bias, 2, 7) == IntDispatchWitness(value: 256)
  assert bit_dispatch_int(6 + dispatch_bias, 2, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(6 + dispatch_bias, 7, 0) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(6 + dispatch_bias, 7, 1) == IntDispatchWitness(value: 14)
  assert bit_dispatch_int(6 + dispatch_bias, 7, 2) == IntDispatchWitness(value: 28)
  assert bit_dispatch_int(6 + dispatch_bias, 7, 7) == IntDispatchWitness(value: 896)
  assert bit_dispatch_int(6 + dispatch_bias, 7, 63) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(6 + dispatch_bias, 63, 0) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(6 + dispatch_bias, 63, 1) == IntDispatchWitness(value: 126)
  assert bit_dispatch_int(6 + dispatch_bias, 63, 2) == IntDispatchWitness(value: 252)
  assert bit_dispatch_int(6 + dispatch_bias, 63, 7) == IntDispatchWitness(value: 8064)
  assert bit_dispatch_int(6 + dispatch_bias, 63, 63) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(6 + dispatch_bias, 255, 0) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(6 + dispatch_bias, 255, 1) == IntDispatchWitness(value: 510)
  assert bit_dispatch_int(6 + dispatch_bias, 255, 2) == IntDispatchWitness(value: 1020)
  assert bit_dispatch_int(6 + dispatch_bias, 255, 7) == IntDispatchWitness(value: 32640)
  assert bit_dispatch_int(6 + dispatch_bias, 255, 63) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(6 + dispatch_bias, 9223372036854775807, 0) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(6 + dispatch_bias, 9223372036854775807, 1) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(6 + dispatch_bias, 9223372036854775807, 2) == IntDispatchWitness(value: (0 - 4))
  assert bit_dispatch_int(6 + dispatch_bias, 9223372036854775807, 7) == IntDispatchWitness(value: (0 - 128))
  assert bit_dispatch_int(6 + dispatch_bias, 9223372036854775807, 63) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 1), 0) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 1), 1) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 1), 2) == IntDispatchWitness(value: (0 - 4))
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 1), 7) == IntDispatchWitness(value: (0 - 128))
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 1), 63) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 2), 0) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 2), 1) == IntDispatchWitness(value: (0 - 4))
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 2), 2) == IntDispatchWitness(value: (0 - 8))
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 2), 7) == IntDispatchWitness(value: (0 - 256))
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 2), 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 9223372036854775807 - 1), 0) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 9223372036854775807 - 1), 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 9223372036854775807 - 1), 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 9223372036854775807 - 1), 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(6 + dispatch_bias, (0 - 9223372036854775807 - 1), 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 0, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 0, 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 0, 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 0, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 0, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 1, 0) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(7 + dispatch_bias, 1, 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 1, 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 1, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 1, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 2, 0) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(7 + dispatch_bias, 2, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(7 + dispatch_bias, 2, 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 2, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 2, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 7, 0) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(7 + dispatch_bias, 7, 1) == IntDispatchWitness(value: 3)
  assert bit_dispatch_int(7 + dispatch_bias, 7, 2) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(7 + dispatch_bias, 7, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 7, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 63, 0) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(7 + dispatch_bias, 63, 1) == IntDispatchWitness(value: 31)
  assert bit_dispatch_int(7 + dispatch_bias, 63, 2) == IntDispatchWitness(value: 15)
  assert bit_dispatch_int(7 + dispatch_bias, 63, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 63, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 255, 0) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(7 + dispatch_bias, 255, 1) == IntDispatchWitness(value: 127)
  assert bit_dispatch_int(7 + dispatch_bias, 255, 2) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(7 + dispatch_bias, 255, 7) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(7 + dispatch_bias, 255, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, 9223372036854775807, 0) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(7 + dispatch_bias, 9223372036854775807, 1) == IntDispatchWitness(value: 4611686018427387903)
  assert bit_dispatch_int(7 + dispatch_bias, 9223372036854775807, 2) == IntDispatchWitness(value: 2305843009213693951)
  assert bit_dispatch_int(7 + dispatch_bias, 9223372036854775807, 7) == IntDispatchWitness(value: 72057594037927935)
  assert bit_dispatch_int(7 + dispatch_bias, 9223372036854775807, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 1), 0) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 1), 1) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 1), 2) == IntDispatchWitness(value: 4611686018427387903)
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 1), 7) == IntDispatchWitness(value: 144115188075855871)
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 1), 63) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 2), 0) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 2), 1) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 2), 2) == IntDispatchWitness(value: 4611686018427387903)
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 2), 7) == IntDispatchWitness(value: 144115188075855871)
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 2), 63) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 9223372036854775807 - 1), 0) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 9223372036854775807 - 1), 1) == IntDispatchWitness(value: 4611686018427387904)
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 9223372036854775807 - 1), 2) == IntDispatchWitness(value: 2305843009213693952)
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 9223372036854775807 - 1), 7) == IntDispatchWitness(value: 72057594037927936)
  assert bit_dispatch_int(7 + dispatch_bias, (0 - 9223372036854775807 - 1), 63) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(8 + dispatch_bias, 0, 0) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 0, 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 0, 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 0, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 0, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 1, 0) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(8 + dispatch_bias, 1, 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 1, 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 1, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 1, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 2, 0) == IntDispatchWitness(value: 2)
  assert bit_dispatch_int(8 + dispatch_bias, 2, 1) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(8 + dispatch_bias, 2, 2) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 2, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 2, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 7, 0) == IntDispatchWitness(value: 7)
  assert bit_dispatch_int(8 + dispatch_bias, 7, 1) == IntDispatchWitness(value: 3)
  assert bit_dispatch_int(8 + dispatch_bias, 7, 2) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(8 + dispatch_bias, 7, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 7, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 63, 0) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(8 + dispatch_bias, 63, 1) == IntDispatchWitness(value: 31)
  assert bit_dispatch_int(8 + dispatch_bias, 63, 2) == IntDispatchWitness(value: 15)
  assert bit_dispatch_int(8 + dispatch_bias, 63, 7) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 63, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 255, 0) == IntDispatchWitness(value: 255)
  assert bit_dispatch_int(8 + dispatch_bias, 255, 1) == IntDispatchWitness(value: 127)
  assert bit_dispatch_int(8 + dispatch_bias, 255, 2) == IntDispatchWitness(value: 63)
  assert bit_dispatch_int(8 + dispatch_bias, 255, 7) == IntDispatchWitness(value: 1)
  assert bit_dispatch_int(8 + dispatch_bias, 255, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, 9223372036854775807, 0) == IntDispatchWitness(value: 9223372036854775807)
  assert bit_dispatch_int(8 + dispatch_bias, 9223372036854775807, 1) == IntDispatchWitness(value: 4611686018427387903)
  assert bit_dispatch_int(8 + dispatch_bias, 9223372036854775807, 2) == IntDispatchWitness(value: 2305843009213693951)
  assert bit_dispatch_int(8 + dispatch_bias, 9223372036854775807, 7) == IntDispatchWitness(value: 72057594037927935)
  assert bit_dispatch_int(8 + dispatch_bias, 9223372036854775807, 63) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 1), 0) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 1), 1) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 1), 2) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 1), 7) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 1), 63) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 2), 0) == IntDispatchWitness(value: (0 - 2))
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 2), 1) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 2), 2) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 2), 7) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 2), 63) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 9223372036854775807 - 1), 0) == IntDispatchWitness(value: (0 - 9223372036854775807 - 1))
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 9223372036854775807 - 1), 1) == IntDispatchWitness(value: (0 - 4611686018427387904))
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 9223372036854775807 - 1), 2) == IntDispatchWitness(value: (0 - 2305843009213693952))
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 9223372036854775807 - 1), 7) == IntDispatchWitness(value: (0 - 72057594037927936))
  assert bit_dispatch_int(8 + dispatch_bias, (0 - 9223372036854775807 - 1), 63) == IntDispatchWitness(value: (0 - 1))
  assert bit_dispatch_bool(dispatch_bias, true, 0, 0) == BoolDispatchWitness(value: false)
  assert bit_dispatch_bool(dispatch_bias, false, 0, 0) == BoolDispatchWitness(value: true)
  assert bit_dispatch_bool(1 + dispatch_bias, false, 1, 64) == BoolDispatchWitness(value: false)
  assert bit_dispatch_int(9 + dispatch_bias, 0, 1) == IntDispatchWitness(value: 0)
  assert bit_dispatch_int(9 + dispatch_bias, 12, 8) == IntDispatchWitness(value: 16)
  assert bit_dispatch_int(9 + dispatch_bias, 4096, 4096) == IntDispatchWitness(value: 4096)
  assert bit_dispatch_int(9 + dispatch_bias, 4097, 4096) == IntDispatchWitness(value: 8192)
  assert bit_dispatch_int(9 + dispatch_bias, 9223372036854775807, 1) == IntDispatchWitness(value: 9223372036854775807)
  assert conflict_message(0, 0, "x") == {code: "TS2300", message: "Duplicate identifier 'x'."}
  assert conflict_message(2, 0, "é") == {code: "TS2451", message: "Cannot redeclare block-scoped variable 'é'."}
  assert conflict_message(384, 0, "enum") == {code: "TS2567", message: "Enum declarations can only merge with namespace or other enum declarations."}
  assert conflict_message(0, 128, "enum") == {code: "TS2567", message: "Enum declarations can only merge with namespace or other enum declarations."}
  assert conflict_message(386, 0, "enum") == {code: "TS2567", message: "Enum declarations can only merge with namespace or other enum declarations."}
  assert conflict_message(1, 16, "x") == {code: "TS2300", message: "Duplicate identifier 'x'."}
} else if args[0] == "bit-bit_and--1-0" {
  let dispatch_bias = args[0].byte_len() - 16
  assert bit_dispatch_int(0 + dispatch_bias, -1, 0) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-bit_and-0--1" {
  let dispatch_bias = args[0].byte_len() - 16
  assert bit_dispatch_int(0 + dispatch_bias, 0, -1) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-bit_or--1-0" {
  let dispatch_bias = args[0].byte_len() - 15
  assert bit_dispatch_int(1 + dispatch_bias, -1, 0) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-bit_or-0--1" {
  let dispatch_bias = args[0].byte_len() - 15
  assert bit_dispatch_int(1 + dispatch_bias, 0, -1) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-clear_bits--1-0" {
  let dispatch_bias = args[0].byte_len() - 19
  assert bit_dispatch_int(2 + dispatch_bias, -1, 0) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-clear_bits-0--1" {
  let dispatch_bias = args[0].byte_len() - 19
  assert bit_dispatch_int(2 + dispatch_bias, 0, -1) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-word_shl--1" {
  let dispatch_bias = args[0].byte_len() - 15
  assert bit_dispatch_int(6 + dispatch_bias, -1, -1) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-word_shl-64" {
  let dispatch_bias = args[0].byte_len() - 15
  assert bit_dispatch_int(6 + dispatch_bias, -1, 64) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-word_shl-9223372036854775807" {
  let dispatch_bias = args[0].byte_len() - 32
  assert bit_dispatch_int(6 + dispatch_bias, -1, 9223372036854775807) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-word_shr--1" {
  let dispatch_bias = args[0].byte_len() - 15
  assert bit_dispatch_int(7 + dispatch_bias, -1, -1) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-word_shr-64" {
  let dispatch_bias = args[0].byte_len() - 15
  assert bit_dispatch_int(7 + dispatch_bias, -1, 64) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-word_shr-9223372036854775807" {
  let dispatch_bias = args[0].byte_len() - 32
  assert bit_dispatch_int(7 + dispatch_bias, -1, 9223372036854775807) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-word_sar--1" {
  let dispatch_bias = args[0].byte_len() - 15
  assert bit_dispatch_int(8 + dispatch_bias, -1, -1) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-word_sar-64" {
  let dispatch_bias = args[0].byte_len() - 15
  assert bit_dispatch_int(8 + dispatch_bias, -1, 64) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-word_sar-9223372036854775807" {
  let dispatch_bias = args[0].byte_len() - 32
  assert bit_dispatch_int(8 + dispatch_bias, -1, 9223372036854775807) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-receiver-first" {
  let dispatch_bias = args[0].byte_len() - 18
  assert bit_dispatch_int(10 + dispatch_bias, 1, 1) == IntDispatchWitness(value: 0)
}  else if args[0] == "bit-argument-first-before-shift" {
  let dispatch_bias = args[0].byte_len() - 31
  assert bit_dispatch_int(11 + dispatch_bias, 1, 1) == IntDispatchWitness(value: 0)
} else if args[0] == "tag-success" {
  let alpha = prepared_alpha()
  let beta = prepared_beta()
  let a: Any = alpha
  let b: Any = beta
  assert alpha == tag_alpha.Ready and beta == tag_beta.Ready
  assert a != b
  assert a.require(tag_alpha.Alpha)? == alpha
  assert a.require(tag_beta.Beta) is Err(_)
  assert b.require(tag_alpha.Alpha) is Err(_)
  assert prepared_compare(tag_alpha.Ready)
  assert !prepared_compare(tag_alpha.Held)
  assert prepared_choice(true) == tag_alpha.Ready and prepared_choice(false) == tag_alpha.Held
  assert prepared_match() == 1
  assert prepared_after_increment(0) == tag_alpha.Ready and prepared_after_increment(-2) == tag_alpha.Held
  assert prepared_default() == tag_alpha.Held
  assert prepared_default(tag_alpha.Ready) == tag_alpha.Ready
  assert prepared_list(0) == tag_alpha.Ready and prepared_list(1) == tag_alpha.Held
  assert json.encode(prepared_wire())? == "\"ready-v1\""
  let tagged = prepared_record()
  assert tagged.state == tag_alpha.Ready and tagged.extra == 41
  let narrow: Narrow = tagged
  let opaque: Any = narrow
  assert opaque.require(Tagged)? == tagged
  assert opaque.require_exact(Narrow) is Err(_)
  assert opaque.require_stripped(Narrow)? == Narrow(state: tag_alpha.Ready)
  assert prepared_payload() == .Item(7)
  assert dynamic_payload(11) == .Item(11)
  print "constant tag controls ok"
} else if args[0] == "tag-overflow" {
  let result = prepared_after_increment(9223372036854775807)
  assert result == tag_alpha.Ready
  exit 0
} else if args[0] == "bytes" or args[0] == "bytes-fault" {
  run_bytes_controls(args[0])
} else {
  assert false
}
