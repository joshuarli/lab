type Row = {weight: Int}
pure make(ok: Bool) -> Result[Row, Str] {
  if ok { Ok({weight: 7}) } else { Err("kept") }
}
pure int_result(ok: Bool) -> Result[List[Int], Str] {
  if ok { Ok([3, 5]) } else { Err("index-source") }
}
pure str_result(ok: Bool) -> Result[Str, Str] {
  if ok { Ok("abc") } else { Err("method-source") }
}
pure captured_optional(value: Row?) { try { value?.weight } }
pure captured_result(value: Result[Row, Str]) { try { (value?).weight } }
pure read_weight(ok: Bool) -> Result[Int, Str] { Ok((make(ok)?).weight) }
pure read_index(ok: Bool) -> Result[Int, Str] { Ok((int_result(ok)?)[1]) }
pure read_method(ok: Bool) -> Result[Int, Str] { Ok((str_result(ok)?).byte_len()) }
pure index_bad() -> Result[Int, Str] { Err("argument") }
let expect_weight: Result[Int, Str] = Ok(7)
let weight_failure: Result[Int, Str] = Err("kept")
let expect_index: Result[Int, Str] = Ok(5)
let index_failure: Result[Int, Str] = Err("index-source")
let expect_method: Result[Int, Str] = Ok(3)
let method_failure: Result[Int, Str] = Err("method-source")
assert read_weight(true) == expect_weight
assert read_weight(false) == weight_failure
assert read_index(true) == expect_index
assert read_index(false) == index_failure
assert read_method(true) == expect_method
assert read_method(false) == method_failure
let available: Row? = {weight: 9}
let absent: Row? = null
let good_result: Result[Row, Str] = make(true)
let bad_result: Result[Row, Str] = make(false)
let expected_present: Result[Int?] = Ok(9)
let expected_absent: Result[Int?] = Ok(null)
assert captured_optional(available) == expected_present
assert captured_optional(absent) == expected_absent
assert captured_result(good_result) == expect_weight
assert captured_result(bad_result) == weight_failure
let missing: List[Int]? = null
let present: List[Int]? = [10]
let skipped: Result[Int?, Str] = try { missing?[index_bad()?] }
let evaluated: Result[Int?, Str] = try { present?[index_bad()?] }
let skip_expected: Result[Int?, Str] = Ok(null)
let eval_expected: Result[Int?, Str] = Err("argument")
assert skipped == skip_expected
assert evaluated == eval_expected
let nested: Result[Row?, Str] = Ok(null)
assert (nested?)?.weight == null
let plain = Row(weight: 1)
assert plain.weight == 1
print "owned-cases-ok"
