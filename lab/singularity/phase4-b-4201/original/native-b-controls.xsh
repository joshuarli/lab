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

if args[0] == "bit-success" {
  assert fn_bit_and(0, 0) == 0
  assert fn_bit_and(0, 1) == 0
  assert fn_bit_and(0, 2) == 0
  assert fn_bit_and(0, 7) == 0
  assert fn_bit_and(0, 63) == 0
  assert fn_bit_and(0, 255) == 0
  assert fn_bit_and(0, 9223372036854775807) == 0
  assert fn_bit_and(1, 0) == 0
  assert fn_bit_and(1, 1) == 1
  assert fn_bit_and(1, 2) == 0
  assert fn_bit_and(1, 7) == 1
  assert fn_bit_and(1, 63) == 1
  assert fn_bit_and(1, 255) == 1
  assert fn_bit_and(1, 9223372036854775807) == 1
  assert fn_bit_and(2, 0) == 0
  assert fn_bit_and(2, 1) == 0
  assert fn_bit_and(2, 2) == 2
  assert fn_bit_and(2, 7) == 2
  assert fn_bit_and(2, 63) == 2
  assert fn_bit_and(2, 255) == 2
  assert fn_bit_and(2, 9223372036854775807) == 2
  assert fn_bit_and(7, 0) == 0
  assert fn_bit_and(7, 1) == 1
  assert fn_bit_and(7, 2) == 2
  assert fn_bit_and(7, 7) == 7
  assert fn_bit_and(7, 63) == 7
  assert fn_bit_and(7, 255) == 7
  assert fn_bit_and(7, 9223372036854775807) == 7
  assert fn_bit_and(63, 0) == 0
  assert fn_bit_and(63, 1) == 1
  assert fn_bit_and(63, 2) == 2
  assert fn_bit_and(63, 7) == 7
  assert fn_bit_and(63, 63) == 63
  assert fn_bit_and(63, 255) == 63
  assert fn_bit_and(63, 9223372036854775807) == 63
  assert fn_bit_and(255, 0) == 0
  assert fn_bit_and(255, 1) == 1
  assert fn_bit_and(255, 2) == 2
  assert fn_bit_and(255, 7) == 7
  assert fn_bit_and(255, 63) == 63
  assert fn_bit_and(255, 255) == 255
  assert fn_bit_and(255, 9223372036854775807) == 255
  assert fn_bit_and(9223372036854775807, 0) == 0
  assert fn_bit_and(9223372036854775807, 1) == 1
  assert fn_bit_and(9223372036854775807, 2) == 2
  assert fn_bit_and(9223372036854775807, 7) == 7
  assert fn_bit_and(9223372036854775807, 63) == 63
  assert fn_bit_and(9223372036854775807, 255) == 255
  assert fn_bit_and(9223372036854775807, 9223372036854775807) == 9223372036854775807
  assert fn_bit_or(0, 0) == 0
  assert fn_bit_or(0, 1) == 1
  assert fn_bit_or(0, 2) == 2
  assert fn_bit_or(0, 7) == 7
  assert fn_bit_or(0, 63) == 63
  assert fn_bit_or(0, 255) == 255
  assert fn_bit_or(0, 9223372036854775807) == 9223372036854775807
  assert fn_bit_or(1, 0) == 1
  assert fn_bit_or(1, 1) == 1
  assert fn_bit_or(1, 2) == 3
  assert fn_bit_or(1, 7) == 7
  assert fn_bit_or(1, 63) == 63
  assert fn_bit_or(1, 255) == 255
  assert fn_bit_or(1, 9223372036854775807) == 9223372036854775807
  assert fn_bit_or(2, 0) == 2
  assert fn_bit_or(2, 1) == 3
  assert fn_bit_or(2, 2) == 2
  assert fn_bit_or(2, 7) == 7
  assert fn_bit_or(2, 63) == 63
  assert fn_bit_or(2, 255) == 255
  assert fn_bit_or(2, 9223372036854775807) == 9223372036854775807
  assert fn_bit_or(7, 0) == 7
  assert fn_bit_or(7, 1) == 7
  assert fn_bit_or(7, 2) == 7
  assert fn_bit_or(7, 7) == 7
  assert fn_bit_or(7, 63) == 63
  assert fn_bit_or(7, 255) == 255
  assert fn_bit_or(7, 9223372036854775807) == 9223372036854775807
  assert fn_bit_or(63, 0) == 63
  assert fn_bit_or(63, 1) == 63
  assert fn_bit_or(63, 2) == 63
  assert fn_bit_or(63, 7) == 63
  assert fn_bit_or(63, 63) == 63
  assert fn_bit_or(63, 255) == 255
  assert fn_bit_or(63, 9223372036854775807) == 9223372036854775807
  assert fn_bit_or(255, 0) == 255
  assert fn_bit_or(255, 1) == 255
  assert fn_bit_or(255, 2) == 255
  assert fn_bit_or(255, 7) == 255
  assert fn_bit_or(255, 63) == 255
  assert fn_bit_or(255, 255) == 255
  assert fn_bit_or(255, 9223372036854775807) == 9223372036854775807
  assert fn_bit_or(9223372036854775807, 0) == 9223372036854775807
  assert fn_bit_or(9223372036854775807, 1) == 9223372036854775807
  assert fn_bit_or(9223372036854775807, 2) == 9223372036854775807
  assert fn_bit_or(9223372036854775807, 7) == 9223372036854775807
  assert fn_bit_or(9223372036854775807, 63) == 9223372036854775807
  assert fn_bit_or(9223372036854775807, 255) == 9223372036854775807
  assert fn_bit_or(9223372036854775807, 9223372036854775807) == 9223372036854775807
  assert fn_clear_bits(0, 0) == 0
  assert fn_clear_bits(0, 1) == 0
  assert fn_clear_bits(0, 2) == 0
  assert fn_clear_bits(0, 7) == 0
  assert fn_clear_bits(0, 63) == 0
  assert fn_clear_bits(0, 255) == 0
  assert fn_clear_bits(0, 9223372036854775807) == 0
  assert fn_clear_bits(1, 0) == 1
  assert fn_clear_bits(1, 1) == 0
  assert fn_clear_bits(1, 2) == 1
  assert fn_clear_bits(1, 7) == 0
  assert fn_clear_bits(1, 63) == 0
  assert fn_clear_bits(1, 255) == 0
  assert fn_clear_bits(1, 9223372036854775807) == 0
  assert fn_clear_bits(2, 0) == 2
  assert fn_clear_bits(2, 1) == 2
  assert fn_clear_bits(2, 2) == 0
  assert fn_clear_bits(2, 7) == 0
  assert fn_clear_bits(2, 63) == 0
  assert fn_clear_bits(2, 255) == 0
  assert fn_clear_bits(2, 9223372036854775807) == 0
  assert fn_clear_bits(7, 0) == 7
  assert fn_clear_bits(7, 1) == 6
  assert fn_clear_bits(7, 2) == 5
  assert fn_clear_bits(7, 7) == 0
  assert fn_clear_bits(7, 63) == 0
  assert fn_clear_bits(7, 255) == 0
  assert fn_clear_bits(7, 9223372036854775807) == 0
  assert fn_clear_bits(63, 0) == 63
  assert fn_clear_bits(63, 1) == 62
  assert fn_clear_bits(63, 2) == 61
  assert fn_clear_bits(63, 7) == 56
  assert fn_clear_bits(63, 63) == 0
  assert fn_clear_bits(63, 255) == 0
  assert fn_clear_bits(63, 9223372036854775807) == 0
  assert fn_clear_bits(255, 0) == 255
  assert fn_clear_bits(255, 1) == 254
  assert fn_clear_bits(255, 2) == 253
  assert fn_clear_bits(255, 7) == 248
  assert fn_clear_bits(255, 63) == 192
  assert fn_clear_bits(255, 255) == 0
  assert fn_clear_bits(255, 9223372036854775807) == 0
  assert fn_clear_bits(9223372036854775807, 0) == 9223372036854775807
  assert fn_clear_bits(9223372036854775807, 1) == 9223372036854775806
  assert fn_clear_bits(9223372036854775807, 2) == 9223372036854775805
  assert fn_clear_bits(9223372036854775807, 7) == 9223372036854775800
  assert fn_clear_bits(9223372036854775807, 63) == 9223372036854775744
  assert fn_clear_bits(9223372036854775807, 255) == 9223372036854775552
  assert fn_clear_bits(9223372036854775807, 9223372036854775807) == 0
  assert fn_word_and(0, 0) == 0
  assert fn_word_and(0, 1) == 0
  assert fn_word_and(0, 2) == 0
  assert fn_word_and(0, 7) == 0
  assert fn_word_and(0, 63) == 0
  assert fn_word_and(0, 255) == 0
  assert fn_word_and(0, 9223372036854775807) == 0
  assert fn_word_and(0, (0 - 1)) == 0
  assert fn_word_and(0, (0 - 2)) == 0
  assert fn_word_and(0, (0 - 9223372036854775807 - 1)) == 0
  assert fn_word_and(1, 0) == 0
  assert fn_word_and(1, 1) == 1
  assert fn_word_and(1, 2) == 0
  assert fn_word_and(1, 7) == 1
  assert fn_word_and(1, 63) == 1
  assert fn_word_and(1, 255) == 1
  assert fn_word_and(1, 9223372036854775807) == 1
  assert fn_word_and(1, (0 - 1)) == 1
  assert fn_word_and(1, (0 - 2)) == 0
  assert fn_word_and(1, (0 - 9223372036854775807 - 1)) == 0
  assert fn_word_and(2, 0) == 0
  assert fn_word_and(2, 1) == 0
  assert fn_word_and(2, 2) == 2
  assert fn_word_and(2, 7) == 2
  assert fn_word_and(2, 63) == 2
  assert fn_word_and(2, 255) == 2
  assert fn_word_and(2, 9223372036854775807) == 2
  assert fn_word_and(2, (0 - 1)) == 2
  assert fn_word_and(2, (0 - 2)) == 2
  assert fn_word_and(2, (0 - 9223372036854775807 - 1)) == 0
  assert fn_word_and(7, 0) == 0
  assert fn_word_and(7, 1) == 1
  assert fn_word_and(7, 2) == 2
  assert fn_word_and(7, 7) == 7
  assert fn_word_and(7, 63) == 7
  assert fn_word_and(7, 255) == 7
  assert fn_word_and(7, 9223372036854775807) == 7
  assert fn_word_and(7, (0 - 1)) == 7
  assert fn_word_and(7, (0 - 2)) == 6
  assert fn_word_and(7, (0 - 9223372036854775807 - 1)) == 0
  assert fn_word_and(63, 0) == 0
  assert fn_word_and(63, 1) == 1
  assert fn_word_and(63, 2) == 2
  assert fn_word_and(63, 7) == 7
  assert fn_word_and(63, 63) == 63
  assert fn_word_and(63, 255) == 63
  assert fn_word_and(63, 9223372036854775807) == 63
  assert fn_word_and(63, (0 - 1)) == 63
  assert fn_word_and(63, (0 - 2)) == 62
  assert fn_word_and(63, (0 - 9223372036854775807 - 1)) == 0
  assert fn_word_and(255, 0) == 0
  assert fn_word_and(255, 1) == 1
  assert fn_word_and(255, 2) == 2
  assert fn_word_and(255, 7) == 7
  assert fn_word_and(255, 63) == 63
  assert fn_word_and(255, 255) == 255
  assert fn_word_and(255, 9223372036854775807) == 255
  assert fn_word_and(255, (0 - 1)) == 255
  assert fn_word_and(255, (0 - 2)) == 254
  assert fn_word_and(255, (0 - 9223372036854775807 - 1)) == 0
  assert fn_word_and(9223372036854775807, 0) == 0
  assert fn_word_and(9223372036854775807, 1) == 1
  assert fn_word_and(9223372036854775807, 2) == 2
  assert fn_word_and(9223372036854775807, 7) == 7
  assert fn_word_and(9223372036854775807, 63) == 63
  assert fn_word_and(9223372036854775807, 255) == 255
  assert fn_word_and(9223372036854775807, 9223372036854775807) == 9223372036854775807
  assert fn_word_and(9223372036854775807, (0 - 1)) == 9223372036854775807
  assert fn_word_and(9223372036854775807, (0 - 2)) == 9223372036854775806
  assert fn_word_and(9223372036854775807, (0 - 9223372036854775807 - 1)) == 0
  assert fn_word_and((0 - 1), 0) == 0
  assert fn_word_and((0 - 1), 1) == 1
  assert fn_word_and((0 - 1), 2) == 2
  assert fn_word_and((0 - 1), 7) == 7
  assert fn_word_and((0 - 1), 63) == 63
  assert fn_word_and((0 - 1), 255) == 255
  assert fn_word_and((0 - 1), 9223372036854775807) == 9223372036854775807
  assert fn_word_and((0 - 1), (0 - 1)) == (0 - 1)
  assert fn_word_and((0 - 1), (0 - 2)) == (0 - 2)
  assert fn_word_and((0 - 1), (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775807 - 1)
  assert fn_word_and((0 - 2), 0) == 0
  assert fn_word_and((0 - 2), 1) == 0
  assert fn_word_and((0 - 2), 2) == 2
  assert fn_word_and((0 - 2), 7) == 6
  assert fn_word_and((0 - 2), 63) == 62
  assert fn_word_and((0 - 2), 255) == 254
  assert fn_word_and((0 - 2), 9223372036854775807) == 9223372036854775806
  assert fn_word_and((0 - 2), (0 - 1)) == (0 - 2)
  assert fn_word_and((0 - 2), (0 - 2)) == (0 - 2)
  assert fn_word_and((0 - 2), (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775807 - 1)
  assert fn_word_and((0 - 9223372036854775807 - 1), 0) == 0
  assert fn_word_and((0 - 9223372036854775807 - 1), 1) == 0
  assert fn_word_and((0 - 9223372036854775807 - 1), 2) == 0
  assert fn_word_and((0 - 9223372036854775807 - 1), 7) == 0
  assert fn_word_and((0 - 9223372036854775807 - 1), 63) == 0
  assert fn_word_and((0 - 9223372036854775807 - 1), 255) == 0
  assert fn_word_and((0 - 9223372036854775807 - 1), 9223372036854775807) == 0
  assert fn_word_and((0 - 9223372036854775807 - 1), (0 - 1)) == (0 - 9223372036854775807 - 1)
  assert fn_word_and((0 - 9223372036854775807 - 1), (0 - 2)) == (0 - 9223372036854775807 - 1)
  assert fn_word_and((0 - 9223372036854775807 - 1), (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775807 - 1)
  assert fn_word_or(0, 0) == 0
  assert fn_word_or(0, 1) == 1
  assert fn_word_or(0, 2) == 2
  assert fn_word_or(0, 7) == 7
  assert fn_word_or(0, 63) == 63
  assert fn_word_or(0, 255) == 255
  assert fn_word_or(0, 9223372036854775807) == 9223372036854775807
  assert fn_word_or(0, (0 - 1)) == (0 - 1)
  assert fn_word_or(0, (0 - 2)) == (0 - 2)
  assert fn_word_or(0, (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775807 - 1)
  assert fn_word_or(1, 0) == 1
  assert fn_word_or(1, 1) == 1
  assert fn_word_or(1, 2) == 3
  assert fn_word_or(1, 7) == 7
  assert fn_word_or(1, 63) == 63
  assert fn_word_or(1, 255) == 255
  assert fn_word_or(1, 9223372036854775807) == 9223372036854775807
  assert fn_word_or(1, (0 - 1)) == (0 - 1)
  assert fn_word_or(1, (0 - 2)) == (0 - 1)
  assert fn_word_or(1, (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775807)
  assert fn_word_or(2, 0) == 2
  assert fn_word_or(2, 1) == 3
  assert fn_word_or(2, 2) == 2
  assert fn_word_or(2, 7) == 7
  assert fn_word_or(2, 63) == 63
  assert fn_word_or(2, 255) == 255
  assert fn_word_or(2, 9223372036854775807) == 9223372036854775807
  assert fn_word_or(2, (0 - 1)) == (0 - 1)
  assert fn_word_or(2, (0 - 2)) == (0 - 2)
  assert fn_word_or(2, (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775806)
  assert fn_word_or(7, 0) == 7
  assert fn_word_or(7, 1) == 7
  assert fn_word_or(7, 2) == 7
  assert fn_word_or(7, 7) == 7
  assert fn_word_or(7, 63) == 63
  assert fn_word_or(7, 255) == 255
  assert fn_word_or(7, 9223372036854775807) == 9223372036854775807
  assert fn_word_or(7, (0 - 1)) == (0 - 1)
  assert fn_word_or(7, (0 - 2)) == (0 - 1)
  assert fn_word_or(7, (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775801)
  assert fn_word_or(63, 0) == 63
  assert fn_word_or(63, 1) == 63
  assert fn_word_or(63, 2) == 63
  assert fn_word_or(63, 7) == 63
  assert fn_word_or(63, 63) == 63
  assert fn_word_or(63, 255) == 255
  assert fn_word_or(63, 9223372036854775807) == 9223372036854775807
  assert fn_word_or(63, (0 - 1)) == (0 - 1)
  assert fn_word_or(63, (0 - 2)) == (0 - 1)
  assert fn_word_or(63, (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775745)
  assert fn_word_or(255, 0) == 255
  assert fn_word_or(255, 1) == 255
  assert fn_word_or(255, 2) == 255
  assert fn_word_or(255, 7) == 255
  assert fn_word_or(255, 63) == 255
  assert fn_word_or(255, 255) == 255
  assert fn_word_or(255, 9223372036854775807) == 9223372036854775807
  assert fn_word_or(255, (0 - 1)) == (0 - 1)
  assert fn_word_or(255, (0 - 2)) == (0 - 1)
  assert fn_word_or(255, (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775553)
  assert fn_word_or(9223372036854775807, 0) == 9223372036854775807
  assert fn_word_or(9223372036854775807, 1) == 9223372036854775807
  assert fn_word_or(9223372036854775807, 2) == 9223372036854775807
  assert fn_word_or(9223372036854775807, 7) == 9223372036854775807
  assert fn_word_or(9223372036854775807, 63) == 9223372036854775807
  assert fn_word_or(9223372036854775807, 255) == 9223372036854775807
  assert fn_word_or(9223372036854775807, 9223372036854775807) == 9223372036854775807
  assert fn_word_or(9223372036854775807, (0 - 1)) == (0 - 1)
  assert fn_word_or(9223372036854775807, (0 - 2)) == (0 - 1)
  assert fn_word_or(9223372036854775807, (0 - 9223372036854775807 - 1)) == (0 - 1)
  assert fn_word_or((0 - 1), 0) == (0 - 1)
  assert fn_word_or((0 - 1), 1) == (0 - 1)
  assert fn_word_or((0 - 1), 2) == (0 - 1)
  assert fn_word_or((0 - 1), 7) == (0 - 1)
  assert fn_word_or((0 - 1), 63) == (0 - 1)
  assert fn_word_or((0 - 1), 255) == (0 - 1)
  assert fn_word_or((0 - 1), 9223372036854775807) == (0 - 1)
  assert fn_word_or((0 - 1), (0 - 1)) == (0 - 1)
  assert fn_word_or((0 - 1), (0 - 2)) == (0 - 1)
  assert fn_word_or((0 - 1), (0 - 9223372036854775807 - 1)) == (0 - 1)
  assert fn_word_or((0 - 2), 0) == (0 - 2)
  assert fn_word_or((0 - 2), 1) == (0 - 1)
  assert fn_word_or((0 - 2), 2) == (0 - 2)
  assert fn_word_or((0 - 2), 7) == (0 - 1)
  assert fn_word_or((0 - 2), 63) == (0 - 1)
  assert fn_word_or((0 - 2), 255) == (0 - 1)
  assert fn_word_or((0 - 2), 9223372036854775807) == (0 - 1)
  assert fn_word_or((0 - 2), (0 - 1)) == (0 - 1)
  assert fn_word_or((0 - 2), (0 - 2)) == (0 - 2)
  assert fn_word_or((0 - 2), (0 - 9223372036854775807 - 1)) == (0 - 2)
  assert fn_word_or((0 - 9223372036854775807 - 1), 0) == (0 - 9223372036854775807 - 1)
  assert fn_word_or((0 - 9223372036854775807 - 1), 1) == (0 - 9223372036854775807)
  assert fn_word_or((0 - 9223372036854775807 - 1), 2) == (0 - 9223372036854775806)
  assert fn_word_or((0 - 9223372036854775807 - 1), 7) == (0 - 9223372036854775801)
  assert fn_word_or((0 - 9223372036854775807 - 1), 63) == (0 - 9223372036854775745)
  assert fn_word_or((0 - 9223372036854775807 - 1), 255) == (0 - 9223372036854775553)
  assert fn_word_or((0 - 9223372036854775807 - 1), 9223372036854775807) == (0 - 1)
  assert fn_word_or((0 - 9223372036854775807 - 1), (0 - 1)) == (0 - 1)
  assert fn_word_or((0 - 9223372036854775807 - 1), (0 - 2)) == (0 - 2)
  assert fn_word_or((0 - 9223372036854775807 - 1), (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775807 - 1)
  assert fn_word_xor(0, 0) == 0
  assert fn_word_xor(0, 1) == 1
  assert fn_word_xor(0, 2) == 2
  assert fn_word_xor(0, 7) == 7
  assert fn_word_xor(0, 63) == 63
  assert fn_word_xor(0, 255) == 255
  assert fn_word_xor(0, 9223372036854775807) == 9223372036854775807
  assert fn_word_xor(0, (0 - 1)) == (0 - 1)
  assert fn_word_xor(0, (0 - 2)) == (0 - 2)
  assert fn_word_xor(0, (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775807 - 1)
  assert fn_word_xor(1, 0) == 1
  assert fn_word_xor(1, 1) == 0
  assert fn_word_xor(1, 2) == 3
  assert fn_word_xor(1, 7) == 6
  assert fn_word_xor(1, 63) == 62
  assert fn_word_xor(1, 255) == 254
  assert fn_word_xor(1, 9223372036854775807) == 9223372036854775806
  assert fn_word_xor(1, (0 - 1)) == (0 - 2)
  assert fn_word_xor(1, (0 - 2)) == (0 - 1)
  assert fn_word_xor(1, (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775807)
  assert fn_word_xor(2, 0) == 2
  assert fn_word_xor(2, 1) == 3
  assert fn_word_xor(2, 2) == 0
  assert fn_word_xor(2, 7) == 5
  assert fn_word_xor(2, 63) == 61
  assert fn_word_xor(2, 255) == 253
  assert fn_word_xor(2, 9223372036854775807) == 9223372036854775805
  assert fn_word_xor(2, (0 - 1)) == (0 - 3)
  assert fn_word_xor(2, (0 - 2)) == (0 - 4)
  assert fn_word_xor(2, (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775806)
  assert fn_word_xor(7, 0) == 7
  assert fn_word_xor(7, 1) == 6
  assert fn_word_xor(7, 2) == 5
  assert fn_word_xor(7, 7) == 0
  assert fn_word_xor(7, 63) == 56
  assert fn_word_xor(7, 255) == 248
  assert fn_word_xor(7, 9223372036854775807) == 9223372036854775800
  assert fn_word_xor(7, (0 - 1)) == (0 - 8)
  assert fn_word_xor(7, (0 - 2)) == (0 - 7)
  assert fn_word_xor(7, (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775801)
  assert fn_word_xor(63, 0) == 63
  assert fn_word_xor(63, 1) == 62
  assert fn_word_xor(63, 2) == 61
  assert fn_word_xor(63, 7) == 56
  assert fn_word_xor(63, 63) == 0
  assert fn_word_xor(63, 255) == 192
  assert fn_word_xor(63, 9223372036854775807) == 9223372036854775744
  assert fn_word_xor(63, (0 - 1)) == (0 - 64)
  assert fn_word_xor(63, (0 - 2)) == (0 - 63)
  assert fn_word_xor(63, (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775745)
  assert fn_word_xor(255, 0) == 255
  assert fn_word_xor(255, 1) == 254
  assert fn_word_xor(255, 2) == 253
  assert fn_word_xor(255, 7) == 248
  assert fn_word_xor(255, 63) == 192
  assert fn_word_xor(255, 255) == 0
  assert fn_word_xor(255, 9223372036854775807) == 9223372036854775552
  assert fn_word_xor(255, (0 - 1)) == (0 - 256)
  assert fn_word_xor(255, (0 - 2)) == (0 - 255)
  assert fn_word_xor(255, (0 - 9223372036854775807 - 1)) == (0 - 9223372036854775553)
  assert fn_word_xor(9223372036854775807, 0) == 9223372036854775807
  assert fn_word_xor(9223372036854775807, 1) == 9223372036854775806
  assert fn_word_xor(9223372036854775807, 2) == 9223372036854775805
  assert fn_word_xor(9223372036854775807, 7) == 9223372036854775800
  assert fn_word_xor(9223372036854775807, 63) == 9223372036854775744
  assert fn_word_xor(9223372036854775807, 255) == 9223372036854775552
  assert fn_word_xor(9223372036854775807, 9223372036854775807) == 0
  assert fn_word_xor(9223372036854775807, (0 - 1)) == (0 - 9223372036854775807 - 1)
  assert fn_word_xor(9223372036854775807, (0 - 2)) == (0 - 9223372036854775807)
  assert fn_word_xor(9223372036854775807, (0 - 9223372036854775807 - 1)) == (0 - 1)
  assert fn_word_xor((0 - 1), 0) == (0 - 1)
  assert fn_word_xor((0 - 1), 1) == (0 - 2)
  assert fn_word_xor((0 - 1), 2) == (0 - 3)
  assert fn_word_xor((0 - 1), 7) == (0 - 8)
  assert fn_word_xor((0 - 1), 63) == (0 - 64)
  assert fn_word_xor((0 - 1), 255) == (0 - 256)
  assert fn_word_xor((0 - 1), 9223372036854775807) == (0 - 9223372036854775807 - 1)
  assert fn_word_xor((0 - 1), (0 - 1)) == 0
  assert fn_word_xor((0 - 1), (0 - 2)) == 1
  assert fn_word_xor((0 - 1), (0 - 9223372036854775807 - 1)) == 9223372036854775807
  assert fn_word_xor((0 - 2), 0) == (0 - 2)
  assert fn_word_xor((0 - 2), 1) == (0 - 1)
  assert fn_word_xor((0 - 2), 2) == (0 - 4)
  assert fn_word_xor((0 - 2), 7) == (0 - 7)
  assert fn_word_xor((0 - 2), 63) == (0 - 63)
  assert fn_word_xor((0 - 2), 255) == (0 - 255)
  assert fn_word_xor((0 - 2), 9223372036854775807) == (0 - 9223372036854775807)
  assert fn_word_xor((0 - 2), (0 - 1)) == 1
  assert fn_word_xor((0 - 2), (0 - 2)) == 0
  assert fn_word_xor((0 - 2), (0 - 9223372036854775807 - 1)) == 9223372036854775806
  assert fn_word_xor((0 - 9223372036854775807 - 1), 0) == (0 - 9223372036854775807 - 1)
  assert fn_word_xor((0 - 9223372036854775807 - 1), 1) == (0 - 9223372036854775807)
  assert fn_word_xor((0 - 9223372036854775807 - 1), 2) == (0 - 9223372036854775806)
  assert fn_word_xor((0 - 9223372036854775807 - 1), 7) == (0 - 9223372036854775801)
  assert fn_word_xor((0 - 9223372036854775807 - 1), 63) == (0 - 9223372036854775745)
  assert fn_word_xor((0 - 9223372036854775807 - 1), 255) == (0 - 9223372036854775553)
  assert fn_word_xor((0 - 9223372036854775807 - 1), 9223372036854775807) == (0 - 1)
  assert fn_word_xor((0 - 9223372036854775807 - 1), (0 - 1)) == 9223372036854775807
  assert fn_word_xor((0 - 9223372036854775807 - 1), (0 - 2)) == 9223372036854775806
  assert fn_word_xor((0 - 9223372036854775807 - 1), (0 - 9223372036854775807 - 1)) == 0
  assert fn_word_shl(0, 0) == 0
  assert fn_word_shl(0, 1) == 0
  assert fn_word_shl(0, 2) == 0
  assert fn_word_shl(0, 7) == 0
  assert fn_word_shl(0, 63) == 0
  assert fn_word_shl(1, 0) == 1
  assert fn_word_shl(1, 1) == 2
  assert fn_word_shl(1, 2) == 4
  assert fn_word_shl(1, 7) == 128
  assert fn_word_shl(1, 63) == (0 - 9223372036854775807 - 1)
  assert fn_word_shl(2, 0) == 2
  assert fn_word_shl(2, 1) == 4
  assert fn_word_shl(2, 2) == 8
  assert fn_word_shl(2, 7) == 256
  assert fn_word_shl(2, 63) == 0
  assert fn_word_shl(7, 0) == 7
  assert fn_word_shl(7, 1) == 14
  assert fn_word_shl(7, 2) == 28
  assert fn_word_shl(7, 7) == 896
  assert fn_word_shl(7, 63) == (0 - 9223372036854775807 - 1)
  assert fn_word_shl(63, 0) == 63
  assert fn_word_shl(63, 1) == 126
  assert fn_word_shl(63, 2) == 252
  assert fn_word_shl(63, 7) == 8064
  assert fn_word_shl(63, 63) == (0 - 9223372036854775807 - 1)
  assert fn_word_shl(255, 0) == 255
  assert fn_word_shl(255, 1) == 510
  assert fn_word_shl(255, 2) == 1020
  assert fn_word_shl(255, 7) == 32640
  assert fn_word_shl(255, 63) == (0 - 9223372036854775807 - 1)
  assert fn_word_shl(9223372036854775807, 0) == 9223372036854775807
  assert fn_word_shl(9223372036854775807, 1) == (0 - 2)
  assert fn_word_shl(9223372036854775807, 2) == (0 - 4)
  assert fn_word_shl(9223372036854775807, 7) == (0 - 128)
  assert fn_word_shl(9223372036854775807, 63) == (0 - 9223372036854775807 - 1)
  assert fn_word_shl((0 - 1), 0) == (0 - 1)
  assert fn_word_shl((0 - 1), 1) == (0 - 2)
  assert fn_word_shl((0 - 1), 2) == (0 - 4)
  assert fn_word_shl((0 - 1), 7) == (0 - 128)
  assert fn_word_shl((0 - 1), 63) == (0 - 9223372036854775807 - 1)
  assert fn_word_shl((0 - 2), 0) == (0 - 2)
  assert fn_word_shl((0 - 2), 1) == (0 - 4)
  assert fn_word_shl((0 - 2), 2) == (0 - 8)
  assert fn_word_shl((0 - 2), 7) == (0 - 256)
  assert fn_word_shl((0 - 2), 63) == 0
  assert fn_word_shl((0 - 9223372036854775807 - 1), 0) == (0 - 9223372036854775807 - 1)
  assert fn_word_shl((0 - 9223372036854775807 - 1), 1) == 0
  assert fn_word_shl((0 - 9223372036854775807 - 1), 2) == 0
  assert fn_word_shl((0 - 9223372036854775807 - 1), 7) == 0
  assert fn_word_shl((0 - 9223372036854775807 - 1), 63) == 0
  assert fn_word_shr(0, 0) == 0
  assert fn_word_shr(0, 1) == 0
  assert fn_word_shr(0, 2) == 0
  assert fn_word_shr(0, 7) == 0
  assert fn_word_shr(0, 63) == 0
  assert fn_word_shr(1, 0) == 1
  assert fn_word_shr(1, 1) == 0
  assert fn_word_shr(1, 2) == 0
  assert fn_word_shr(1, 7) == 0
  assert fn_word_shr(1, 63) == 0
  assert fn_word_shr(2, 0) == 2
  assert fn_word_shr(2, 1) == 1
  assert fn_word_shr(2, 2) == 0
  assert fn_word_shr(2, 7) == 0
  assert fn_word_shr(2, 63) == 0
  assert fn_word_shr(7, 0) == 7
  assert fn_word_shr(7, 1) == 3
  assert fn_word_shr(7, 2) == 1
  assert fn_word_shr(7, 7) == 0
  assert fn_word_shr(7, 63) == 0
  assert fn_word_shr(63, 0) == 63
  assert fn_word_shr(63, 1) == 31
  assert fn_word_shr(63, 2) == 15
  assert fn_word_shr(63, 7) == 0
  assert fn_word_shr(63, 63) == 0
  assert fn_word_shr(255, 0) == 255
  assert fn_word_shr(255, 1) == 127
  assert fn_word_shr(255, 2) == 63
  assert fn_word_shr(255, 7) == 1
  assert fn_word_shr(255, 63) == 0
  assert fn_word_shr(9223372036854775807, 0) == 9223372036854775807
  assert fn_word_shr(9223372036854775807, 1) == 4611686018427387903
  assert fn_word_shr(9223372036854775807, 2) == 2305843009213693951
  assert fn_word_shr(9223372036854775807, 7) == 72057594037927935
  assert fn_word_shr(9223372036854775807, 63) == 0
  assert fn_word_shr((0 - 1), 0) == (0 - 1)
  assert fn_word_shr((0 - 1), 1) == 9223372036854775807
  assert fn_word_shr((0 - 1), 2) == 4611686018427387903
  assert fn_word_shr((0 - 1), 7) == 144115188075855871
  assert fn_word_shr((0 - 1), 63) == 1
  assert fn_word_shr((0 - 2), 0) == (0 - 2)
  assert fn_word_shr((0 - 2), 1) == 9223372036854775807
  assert fn_word_shr((0 - 2), 2) == 4611686018427387903
  assert fn_word_shr((0 - 2), 7) == 144115188075855871
  assert fn_word_shr((0 - 2), 63) == 1
  assert fn_word_shr((0 - 9223372036854775807 - 1), 0) == (0 - 9223372036854775807 - 1)
  assert fn_word_shr((0 - 9223372036854775807 - 1), 1) == 4611686018427387904
  assert fn_word_shr((0 - 9223372036854775807 - 1), 2) == 2305843009213693952
  assert fn_word_shr((0 - 9223372036854775807 - 1), 7) == 72057594037927936
  assert fn_word_shr((0 - 9223372036854775807 - 1), 63) == 1
  assert fn_word_sar(0, 0) == 0
  assert fn_word_sar(0, 1) == 0
  assert fn_word_sar(0, 2) == 0
  assert fn_word_sar(0, 7) == 0
  assert fn_word_sar(0, 63) == 0
  assert fn_word_sar(1, 0) == 1
  assert fn_word_sar(1, 1) == 0
  assert fn_word_sar(1, 2) == 0
  assert fn_word_sar(1, 7) == 0
  assert fn_word_sar(1, 63) == 0
  assert fn_word_sar(2, 0) == 2
  assert fn_word_sar(2, 1) == 1
  assert fn_word_sar(2, 2) == 0
  assert fn_word_sar(2, 7) == 0
  assert fn_word_sar(2, 63) == 0
  assert fn_word_sar(7, 0) == 7
  assert fn_word_sar(7, 1) == 3
  assert fn_word_sar(7, 2) == 1
  assert fn_word_sar(7, 7) == 0
  assert fn_word_sar(7, 63) == 0
  assert fn_word_sar(63, 0) == 63
  assert fn_word_sar(63, 1) == 31
  assert fn_word_sar(63, 2) == 15
  assert fn_word_sar(63, 7) == 0
  assert fn_word_sar(63, 63) == 0
  assert fn_word_sar(255, 0) == 255
  assert fn_word_sar(255, 1) == 127
  assert fn_word_sar(255, 2) == 63
  assert fn_word_sar(255, 7) == 1
  assert fn_word_sar(255, 63) == 0
  assert fn_word_sar(9223372036854775807, 0) == 9223372036854775807
  assert fn_word_sar(9223372036854775807, 1) == 4611686018427387903
  assert fn_word_sar(9223372036854775807, 2) == 2305843009213693951
  assert fn_word_sar(9223372036854775807, 7) == 72057594037927935
  assert fn_word_sar(9223372036854775807, 63) == 0
  assert fn_word_sar((0 - 1), 0) == (0 - 1)
  assert fn_word_sar((0 - 1), 1) == (0 - 1)
  assert fn_word_sar((0 - 1), 2) == (0 - 1)
  assert fn_word_sar((0 - 1), 7) == (0 - 1)
  assert fn_word_sar((0 - 1), 63) == (0 - 1)
  assert fn_word_sar((0 - 2), 0) == (0 - 2)
  assert fn_word_sar((0 - 2), 1) == (0 - 1)
  assert fn_word_sar((0 - 2), 2) == (0 - 1)
  assert fn_word_sar((0 - 2), 7) == (0 - 1)
  assert fn_word_sar((0 - 2), 63) == (0 - 1)
  assert fn_word_sar((0 - 9223372036854775807 - 1), 0) == (0 - 9223372036854775807 - 1)
  assert fn_word_sar((0 - 9223372036854775807 - 1), 1) == (0 - 4611686018427387904)
  assert fn_word_sar((0 - 9223372036854775807 - 1), 2) == (0 - 2305843009213693952)
  assert fn_word_sar((0 - 9223372036854775807 - 1), 7) == (0 - 72057594037927936)
  assert fn_word_sar((0 - 9223372036854775807 - 1), 63) == (0 - 1)
  assert negated(true) == false
  assert negated(false) == true
  assert guarded(false, 1, 64) == false
  assert align_up(0, 1) == 0
  assert align_up(12, 8) == 16
  assert align_up(4096, 4096) == 4096
  assert align_up(4097, 4096) == 8192
  assert align_up(9223372036854775807, 1) == 9223372036854775807
  assert conflict_message(0, 0, "x") == {code: "TS2300", message: "Duplicate identifier 'x'."}
  assert conflict_message(2, 0, "é") == {code: "TS2451", message: "Cannot redeclare block-scoped variable 'é'."}
  assert conflict_message(384, 0, "enum") == {code: "TS2567", message: "Enum declarations can only merge with namespace or other enum declarations."}
  assert conflict_message(0, 128, "enum") == {code: "TS2567", message: "Enum declarations can only merge with namespace or other enum declarations."}
  assert conflict_message(386, 0, "enum") == {code: "TS2567", message: "Enum declarations can only merge with namespace or other enum declarations."}
  assert conflict_message(1, 16, "x") == {code: "TS2300", message: "Duplicate identifier 'x'."}
} else if args[0] == "bit-bit_and--1-0" {
  assert fn_bit_and(-1, 0) == 0
}  else if args[0] == "bit-bit_and-0--1" {
  assert fn_bit_and(0, -1) == 0
}  else if args[0] == "bit-bit_or--1-0" {
  assert fn_bit_or(-1, 0) == 0
}  else if args[0] == "bit-bit_or-0--1" {
  assert fn_bit_or(0, -1) == 0
}  else if args[0] == "bit-clear_bits--1-0" {
  assert fn_clear_bits(-1, 0) == 0
}  else if args[0] == "bit-clear_bits-0--1" {
  assert fn_clear_bits(0, -1) == 0
}  else if args[0] == "bit-word_shl--1" {
  assert fn_word_shl(-1, -1) == 0
}  else if args[0] == "bit-word_shl-64" {
  assert fn_word_shl(-1, 64) == 0
}  else if args[0] == "bit-word_shl-9223372036854775807" {
  assert fn_word_shl(-1, 9223372036854775807) == 0
}  else if args[0] == "bit-word_shr--1" {
  assert fn_word_shr(-1, -1) == 0
}  else if args[0] == "bit-word_shr-64" {
  assert fn_word_shr(-1, 64) == 0
}  else if args[0] == "bit-word_shr-9223372036854775807" {
  assert fn_word_shr(-1, 9223372036854775807) == 0
}  else if args[0] == "bit-word_sar--1" {
  assert fn_word_sar(-1, -1) == 0
}  else if args[0] == "bit-word_sar-64" {
  assert fn_word_sar(-1, 64) == 0
}  else if args[0] == "bit-word_sar-9223372036854775807" {
  assert fn_word_sar(-1, 9223372036854775807) == 0
}  else if args[0] == "bit-receiver-first" {
  assert receiver_first(1, 1) == 0
}  else if args[0] == "bit-argument-first-before-shift" {
  assert argument_first_before_shift(1, 1) == 0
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
