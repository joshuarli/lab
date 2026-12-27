##! Assigns every loaded input section an output section, a file offset and an address.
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

if args.is_empty() {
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
} else if args[0] == "bit_and--1-0" {
  assert fn_bit_and(-1, 0) == 0
}  else if args[0] == "bit_and-0--1" {
  assert fn_bit_and(0, -1) == 0
}  else if args[0] == "bit_or--1-0" {
  assert fn_bit_or(-1, 0) == 0
}  else if args[0] == "bit_or-0--1" {
  assert fn_bit_or(0, -1) == 0
}  else if args[0] == "clear_bits--1-0" {
  assert fn_clear_bits(-1, 0) == 0
}  else if args[0] == "clear_bits-0--1" {
  assert fn_clear_bits(0, -1) == 0
}  else if args[0] == "word_shl--1" {
  assert fn_word_shl(-1, -1) == 0
}  else if args[0] == "word_shl-64" {
  assert fn_word_shl(-1, 64) == 0
}  else if args[0] == "word_shl-9223372036854775807" {
  assert fn_word_shl(-1, 9223372036854775807) == 0
}  else if args[0] == "word_shr--1" {
  assert fn_word_shr(-1, -1) == 0
}  else if args[0] == "word_shr-64" {
  assert fn_word_shr(-1, 64) == 0
}  else if args[0] == "word_shr-9223372036854775807" {
  assert fn_word_shr(-1, 9223372036854775807) == 0
}  else if args[0] == "word_sar--1" {
  assert fn_word_sar(-1, -1) == 0
}  else if args[0] == "word_sar-64" {
  assert fn_word_sar(-1, 64) == 0
}  else if args[0] == "word_sar-9223372036854775807" {
  assert fn_word_sar(-1, 9223372036854775807) == 0
}  else if args[0] == "receiver-first" {
  assert receiver_first(1, 1) == 0
}  else if args[0] == "argument-first-before-shift" {
  assert argument_first_before_shift(1, 1) == 0
} else {
  assert false
}
