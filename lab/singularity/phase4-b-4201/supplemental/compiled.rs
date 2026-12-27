use xsh::native_lex::{
    At, Exit, Native, R, Requirement, Runtime, Shape, V, byte_at, count_chars, failure, find,
    ord, parse_int, present, raise, same, text_in, unwrap,
};

pub struct Image {
    shape0: Shape<2>,
    shape1: Shape<7>,
    shape2: Shape<5>,
    shape3: Shape<3>,
    shape4: Shape<1>,
    constant0: V,
    constant1: V,
    constant2: V,
    constant3: V,
    constant4: V,
    constant5: V,
    constant6: V,
    constant7: V,
    constant8: V,
    constant9: V,
    constant10: V,
    constant11: V,
    constant12: V,
    constant13: V,
    constant14: V,
    constant15: V,
}

impl Image {
    pub fn new(rt: &Runtime<'_>) -> Result<Self, String> {
        Ok(Self {
            shape0: rt.shape(["code", "message"]),
            shape1: rt.shape(["align", "data", "group_of", "groups", "members", "near", "splits"]),
            shape2: rt.shape(["byte", "equal", "left", "line", "right"]),
            shape3: rt.shape(["empty", "length", "octet"]),
            shape4: rt.shape(["value"]),
            constant0: V::str("TS2300"),
            constant1: V::str("TS2451"),
            constant2: V::str("TS2567"),
            constant3: V::str("Enum declarations can only merge with namespace or other enum declarations."),
            constant4: rt.prepared(15, 119)?,
            constant5: rt.prepared(16, 121)?,
            constant6: rt.prepared(17, 123)?,
            constant7: rt.prepared(18, 126)?,
            constant8: rt.prepared(19, 130)?,
            constant9: rt.prepared(19, 132)?,
            constant10: rt.prepared(20, 135)?,
            constant11: rt.prepared(21, 149)?,
            constant12: rt.prepared(21, 151)?,
            constant13: rt.prepared(32, 355)?,
            constant14: rt.prepared(32, 356)?,
            constant15: rt.prepared(33, 359)?,
        })
    }
}

fn xsh_0_align_up(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: i64) -> Result<i64, Exit> {
if (s1 <= (1_i64)) { return Ok(s0);
 } else { return Ok({ let receiver = rt.sub(rt.add(s0, s1, At(0, 242, 255))?, (1_i64), At(0, 242, 259))?; let other = rt.sub((0_i64), s1, At(0, 270, 279))?; rt.int_bit_method("word_and", receiver, other, At(0, 241, 280))? });
 }
unreachable!("a body without a value")
}

fn xsh_1_conflict_message(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: i64, s2: &str) -> Result<V, Exit> {
let mut s4 = image.constant0.clone();
let mut s5 = { let mut text = String::new(); text.push_str("Duplicate identifier '"); text.push_str(s2); text.push_str("'."); V::string(text) };
if ({ let receiver = s0; let other = (2_i64); rt.int_bit_method("bit_and", receiver, other, At(0, 532, 568))? } != (0_i64)) { s4 = image.constant1.clone();
s5 = { let mut text = String::new(); text.push_str("Cannot redeclare block-scoped variable '"); text.push_str(s2); text.push_str("'."); V::string(text) };
 }
if (({ let receiver = s0; let other = (384_i64); rt.int_bit_method("bit_and", receiver, other, At(0, 671, 695))? } != (0_i64)) || ({ let receiver = s1; let other = (384_i64); rt.int_bit_method("bit_and", receiver, other, At(0, 704, 731))? } != (0_i64))) { s4 = image.constant2.clone();
s5 = image.constant3.clone();
 }
return Ok({ let f0 = s4; let f1 = s5; image.shape0.record([f0, f1]) });
}

fn xsh_2_fn_bit_and(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: i64) -> Result<i64, Exit> {
return Ok({ let receiver = s0; let other = s1; rt.int_bit_method("bit_and", receiver, other, At(0, 926, 938))? });
}

fn xsh_3_fn_bit_or(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: i64) -> Result<i64, Exit> {
return Ok({ let receiver = s0; let other = s1; rt.int_bit_method("bit_or", receiver, other, At(0, 981, 992))? });
}

fn xsh_4_fn_clear_bits(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: i64) -> Result<i64, Exit> {
return Ok({ let receiver = s0; let other = s1; rt.int_bit_method("clear_bits", receiver, other, At(0, 1039, 1054))? });
}

fn xsh_5_fn_word_and(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: i64) -> Result<i64, Exit> {
return Ok({ let receiver = s0; let other = s1; rt.int_bit_method("word_and", receiver, other, At(0, 1099, 1112))? });
}

fn xsh_6_fn_word_or(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: i64) -> Result<i64, Exit> {
return Ok({ let receiver = s0; let other = s1; rt.int_bit_method("word_or", receiver, other, At(0, 1156, 1168))? });
}

fn xsh_7_fn_word_xor(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: i64) -> Result<i64, Exit> {
return Ok({ let receiver = s0; let other = s1; rt.int_bit_method("word_xor", receiver, other, At(0, 1213, 1226))? });
}

fn xsh_8_fn_word_shl(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: i64) -> Result<i64, Exit> {
return Ok({ let receiver = s0; let other = s1; rt.int_bit_method("word_shl", receiver, other, At(0, 1271, 1284))? });
}

fn xsh_9_fn_word_shr(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: i64) -> Result<i64, Exit> {
return Ok({ let receiver = s0; let other = s1; rt.int_bit_method("word_shr", receiver, other, At(0, 1329, 1342))? });
}

fn xsh_10_fn_word_sar(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: i64) -> Result<i64, Exit> {
return Ok({ let receiver = s0; let other = s1; rt.int_bit_method("word_sar", receiver, other, At(0, 1387, 1400))? });
}

fn xsh_11_negated(rt: &mut Runtime<'_>, image: &Image, s0: bool) -> Result<bool, Exit> {
return Ok(!(s0));
}

fn xsh_12_guarded(rt: &mut Runtime<'_>, image: &Image, s0: bool, s1: i64, s2: i64) -> Result<bool, Exit> {
return Ok((s0 && !(({ let receiver = s1; let other = s2; rt.int_bit_method("word_shl", receiver, other, At(0, 1508, 1521))? } == (0_i64)))));
}

fn xsh_13_receiver_first(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: i64) -> Result<i64, Exit> {
return Ok({ let receiver = rt.div(s0, (0_i64), At(0, 1576, 1581))?; let other = rt.add(s1, (9223372036854775807_i64), At(0, 1592, 1615))?; rt.int_bit_method("word_shl", receiver, other, At(0, 1575, 1616))? });
}

fn xsh_14_argument_first_before_shift(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: i64) -> Result<i64, Exit> {
return Ok({ let receiver = s0; let other = rt.add(s1, (9223372036854775807_i64), At(0, 1688, 1711))?; rt.int_bit_method("word_shl", receiver, other, At(0, 1677, 1712))? });
}

fn xsh_15_prepared_alpha(rt: &mut Runtime<'_>, image: &Image) -> Result<V, Exit> {
return Ok(image.constant4.clone());
}

fn xsh_16_prepared_beta(rt: &mut Runtime<'_>, image: &Image) -> Result<V, Exit> {
return Ok(image.constant5.clone());
}

fn xsh_17_prepared_wire(rt: &mut Runtime<'_>, image: &Image) -> Result<V, Exit> {
return Ok(image.constant6.clone());
}

fn xsh_18_prepared_compare(rt: &mut Runtime<'_>, image: &Image, s0: R<'_>) -> Result<bool, Exit> {
return Ok(same(s0, image.constant7.borrow()));
}

fn xsh_19_prepared_choice(rt: &mut Runtime<'_>, image: &Image, s0: bool) -> Result<V, Exit> {
if s0 { return Ok(image.constant8.clone());
 } else { return Ok(image.constant9.clone());
 }
unreachable!("a body without a value")
}

fn xsh_20_prepared_match(rt: &mut Runtime<'_>, image: &Image) -> Result<i64, Exit> {
return Ok({ let subject = image.constant10.clone(); if subject.borrow().is("Ready") { { (1_i64) } } else if subject.borrow().is("Held") { { (2_i64) } } else { unreachable!("a match that names every variant") } });
}

fn xsh_21_prepared_after_increment(rt: &mut Runtime<'_>, image: &Image, s0: i64) -> Result<V, Exit> {
if (rt.add(s0, (1_i64), At(0, 2750, 2760))? > (0_i64)) { return Ok(image.constant11.clone());
 } else { return Ok(image.constant12.clone());
 }
unreachable!("a body without a value")
}

fn xsh_22_prepared_default(rt: &mut Runtime<'_>, image: &Image, s0: R<'_>) -> Result<V, Exit> {
return Ok(s0.to_owned());
}

fn xsh_27_earlier(rt: &mut Runtime<'_>, image: &Image, s0: R<'_>, s1: i64, s2: i64) -> Result<bool, Exit> {
let mut s4 = rt.list_at(image.shape1.field(s0, 1, At(0, 3712, 3722))?, s1, At(0, 3712, 3725))?.to_owned();
let mut s5 = rt.list_at(image.shape1.field(s0, 1, At(0, 3741, 3751))?, s2, At(0, 3741, 3754))?.to_owned();
if (rt.bytes_len(s4.borrow(), At(0, 3760, 3771))? != rt.bytes_len(s5.borrow(), At(0, 3775, 3787))?) { return Ok((rt.bytes_len(s4.borrow(), At(0, 3797, 3808))? < rt.bytes_len(s5.borrow(), At(0, 3811, 3823))?));
 }
let mut s6 = rt.bytes_compare(s4.borrow(), s5.borrow(), At(0, 3843, 3864))?;
if image.shape2.field(s6.borrow(), 1, At(0, 3870, 3884))?.bool() { return Ok(false);
 }
return Ok((image.shape2.field(s6.borrow(), 2, At(0, 3904, 3917))?.int() < image.shape2.field(s6.borrow(), 4, At(0, 3920, 3934))?.int()));
}

fn xsh_28_sort_run(rt: &mut Runtime<'_>, image: &Image, s0: R<'_>, s1: R<'_>) -> Result<V, Exit> {
let mut s3 = s1.to_owned();
if (s3.borrow().count() < (2_i64)) { return Ok(s3);
 }
{ let start = (1_i64); let end = s3.borrow().count(); let range = rt.range(start, end, At(0, 4068, 4087))?; for value in range { rt.poll(At(0, 4055, 4262))?; let mut s4 = value; let mut s5 = rt.list_at(s3.borrow(), s4, At(0, 4105, 4115))?.int();
let mut s6 = s4;
while ((s6 > (0_i64)) && { let a0 = s0; let a1 = s5; let a2 = rt.list_at(s3.borrow(), rt.sub(s6, (1_i64), At(0, 4181, 4187))?, At(0, 4177, 4188))?.int(); let prior = rt.enter_call(27, At(0, 4156, 4189)); let result = xsh_27_earlier(rt, image, a0, a1, a2); rt.leave_call(prior); result }?) { rt.poll_while(At(0, 4139, 4239))?; { let key = s6; let value = V::int(rt.list_at(s3.borrow(), rt.sub(s6, (1_i64), At(0, 4212, 4218))?, At(0, 4208, 4219))?.int()); rt.list_store(&mut s3, key, value, At(0, 4198, 4220))?; }
s6 = { let value = (1_i64); rt.sub(s6, value, At(0, 4226, 4234))? };
 }
{ let key = s6; let value = V::int(s5); rt.list_store(&mut s3, key, value, At(0, 4244, 4259))?; }
 } }
return Ok(s3);
}

fn xsh_29_shard_order(rt: &mut Runtime<'_>, image: &Image, s0: R<'_>, s1: R<'_>, s2: i64, s3: i64) -> Result<V, Exit> {
let mut s5 = rt.mul(s2, s3, At(0, 4551, 4569))?;
let mut s6 = rt.add(s5, s3, At(0, 4582, 4600))?;
let mut s7 = V::empty_list();
while ((s6 > s5) && (rt.list_at(s1, rt.sub(s6, (1_i64), At(0, 4658, 4665))?, At(0, 4652, 4666))?.int() >= (0_i64))) { rt.poll_while(At(0, 4630, 4715))?; s6 = { let value = (1_i64); rt.sub(s6, value, At(0, 4678, 4687))? };
{ let item = V::int(rt.list_at(s1, s6, At(0, 4700, 4710))?.int()); rt.list_push(&mut s7, item); }
 }
let mut s8 = V::empty_list();
let mut s9 = s7.clone();
let mut s10 = s5;
while (s10 < s6) { rt.poll_while(At(0, 4785, 4999))?; while ((s10 < s6) && (rt.list_at(s1, s10, At(0, 4825, 4834))?.int() >= (0_i64))) { rt.poll_while(At(0, 4806, 4890))?; { let item = V::int(rt.list_at(s1, s10, At(0, 4860, 4869))?.int()); rt.list_push(&mut s9, item); }
s10 = { let value = (1_i64); rt.add(s10, value, At(0, 4877, 4885))? };
 }
{ let value = { let a0 = s0; let a1 = s9.borrow(); let prior = rt.enter_call(28, At(0, 4905, 4929)); let result = xsh_28_sort_run(rt, image, a0, a1); rt.leave_call(prior); result }?; rt.list_extend(&mut s8, &value); }
s9 = V::empty_list();
while ((s10 < s6) && (rt.list_at(s1, s10, At(0, 4970, 4979))?.int() < (0_i64))) { rt.poll_while(At(0, 4951, 4995))?; s10 = { let value = (1_i64); rt.add(s10, value, At(0, 4986, 4993))? };
 }
 }
if !((s9.borrow().count() == 0)) { { let value = { let a0 = s0; let a1 = s9.borrow(); let prior = rt.enter_call(28, At(0, 5037, 5061)); let result = xsh_28_sort_run(rt, image, a0, a1); rt.leave_call(prior); result }?; rt.list_extend(&mut s8, &value); }
 }
return Ok(s8);
}

fn xsh_30_bytes_cmp(rt: &mut Runtime<'_>, image: &Image, s0: R<'_>, s1: R<'_>) -> Result<V, Exit> {
return Ok(rt.bytes_compare(s0, s1, At(0, 5281, 5300))?);
}

fn xsh_31_bytes_probe(rt: &mut Runtime<'_>, image: &Image, s0: R<'_>, s1: i64) -> Result<V, Exit> {
return Ok({ let f0 = V::int(rt.bytes_len(s0, At(0, 5382, 5392))?); let f1 = V::bool(rt.bytes_is_empty(s0, At(0, 5401, 5416))?); let f2 = match rt.bytes_byte_at(s0, s1, At(0, 5425, 5444))? { None => V::int(rt.sub((0_i64), (1_i64), At(0, 5448, 5450))?), Some(value) => { let s3 = value; V::int(s3) } }; image.shape3.record([f1, f0, f2]) });
}

fn xsh_32_bytes_literal_cmp(rt: &mut Runtime<'_>, image: &Image) -> Result<V, Exit> {
return Ok(rt.bytes_compare(image.constant13.borrow(), image.constant14.borrow(), At(0, 5502, 5534))?);
}

fn xsh_33_bytes_prepared_cmp(rt: &mut Runtime<'_>, image: &Image, s0: R<'_>) -> Result<V, Exit> {
return Ok(rt.bytes_compare(image.constant15.borrow(), s0, At(0, 5642, 5680))?);
}

fn xsh_34_bytes_identity(rt: &mut Runtime<'_>, image: &Image, s0: R<'_>) -> Result<V, Exit> {
return Ok(s0.to_owned());
}

fn xsh_38_bit_dispatch_int(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: i64, s2: i64) -> Result<V, Exit> {
let mut s4 = (if (s0 == (0_i64)) { { { let a0 = s1; let a1 = s2; let prior = rt.enter_call(2, At(0, 7929, 7945)); let result = xsh_2_fn_bit_and(rt, image, a0, a1); rt.leave_call(prior); result }? } } else if (s0 == (1_i64)) { { { let a0 = s1; let a1 = s2; let prior = rt.enter_call(3, At(0, 7969, 7984)); let result = xsh_3_fn_bit_or(rt, image, a0, a1); rt.leave_call(prior); result }? } } else if (s0 == (2_i64)) { { { let a0 = s1; let a1 = s2; let prior = rt.enter_call(4, At(0, 8008, 8027)); let result = xsh_4_fn_clear_bits(rt, image, a0, a1); rt.leave_call(prior); result }? } } else if (s0 == (3_i64)) { { { let a0 = s1; let a1 = s2; let prior = rt.enter_call(5, At(0, 8051, 8068)); let result = xsh_5_fn_word_and(rt, image, a0, a1); rt.leave_call(prior); result }? } } else if (s0 == (4_i64)) { { { let a0 = s1; let a1 = s2; let prior = rt.enter_call(6, At(0, 8092, 8108)); let result = xsh_6_fn_word_or(rt, image, a0, a1); rt.leave_call(prior); result }? } } else if (s0 == (5_i64)) { { { let a0 = s1; let a1 = s2; let prior = rt.enter_call(7, At(0, 8132, 8149)); let result = xsh_7_fn_word_xor(rt, image, a0, a1); rt.leave_call(prior); result }? } } else if (s0 == (6_i64)) { { { let a0 = s1; let a1 = s2; let prior = rt.enter_call(8, At(0, 8173, 8190)); let result = xsh_8_fn_word_shl(rt, image, a0, a1); rt.leave_call(prior); result }? } } else if (s0 == (7_i64)) { { { let a0 = s1; let a1 = s2; let prior = rt.enter_call(9, At(0, 8214, 8231)); let result = xsh_9_fn_word_shr(rt, image, a0, a1); rt.leave_call(prior); result }? } } else if (s0 == (8_i64)) { { { let a0 = s1; let a1 = s2; let prior = rt.enter_call(10, At(0, 8255, 8272)); let result = xsh_10_fn_word_sar(rt, image, a0, a1); rt.leave_call(prior); result }? } } else if (s0 == (9_i64)) { { { let a0 = s1; let a1 = s2; let prior = rt.enter_call(0, At(0, 8296, 8310)); let result = xsh_0_align_up(rt, image, a0, a1); rt.leave_call(prior); result }? } } else if (s0 == (10_i64)) { { { let a0 = s1; let a1 = s2; let prior = rt.enter_call(13, At(0, 8335, 8355)); let result = xsh_13_receiver_first(rt, image, a0, a1); rt.leave_call(prior); result }? } } else { { { let a0 = s1; let a1 = s2; let prior = rt.enter_call(14, At(0, 8365, 8398)); let result = xsh_14_argument_first_before_shift(rt, image, a0, a1); rt.leave_call(prior); result }? } });
return Ok({ let f0 = V::int(s4); image.shape4.record([f0]) });
}

fn xsh_39_bit_dispatch_bool(rt: &mut Runtime<'_>, image: &Image, s0: i64, s1: bool, s2: i64, s3: i64) -> Result<V, Exit> {
let mut s5 = (if (s0 == (0_i64)) { { { let a0 = s1; let prior = rt.enter_call(11, At(0, 8550, 8563)); let result = xsh_11_negated(rt, image, a0); rt.leave_call(prior); result }? } } else { { { let a0 = s1; let a1 = s2; let a2 = s3; let prior = rt.enter_call(12, At(0, 8573, 8592)); let result = xsh_12_guarded(rt, image, a0, a1, a2); rt.leave_call(prior); result }? } });
return Ok({ let f0 = V::bool(s5); image.shape4.record([f0]) });
}

pub const NATIVE: &[Native<Image>] = &[
    Native { index: 0, name: "align_up", depth: 1, fallible: false, run: |rt, image, args| xsh_0_align_up(rt, image, args.at(0).int(), args.at(1).int()).map(V::int) },
    Native { index: 1, name: "conflict_message", depth: 1, fallible: false, run: |rt, image, args| xsh_1_conflict_message(rt, image, args.at(0).int(), args.at(1).int(), args.at(2).text()) },
    Native { index: 2, name: "fn_bit_and", depth: 1, fallible: false, run: |rt, image, args| xsh_2_fn_bit_and(rt, image, args.at(0).int(), args.at(1).int()).map(V::int) },
    Native { index: 3, name: "fn_bit_or", depth: 1, fallible: false, run: |rt, image, args| xsh_3_fn_bit_or(rt, image, args.at(0).int(), args.at(1).int()).map(V::int) },
    Native { index: 4, name: "fn_clear_bits", depth: 1, fallible: false, run: |rt, image, args| xsh_4_fn_clear_bits(rt, image, args.at(0).int(), args.at(1).int()).map(V::int) },
    Native { index: 5, name: "fn_word_and", depth: 1, fallible: false, run: |rt, image, args| xsh_5_fn_word_and(rt, image, args.at(0).int(), args.at(1).int()).map(V::int) },
    Native { index: 6, name: "fn_word_or", depth: 1, fallible: false, run: |rt, image, args| xsh_6_fn_word_or(rt, image, args.at(0).int(), args.at(1).int()).map(V::int) },
    Native { index: 7, name: "fn_word_xor", depth: 1, fallible: false, run: |rt, image, args| xsh_7_fn_word_xor(rt, image, args.at(0).int(), args.at(1).int()).map(V::int) },
    Native { index: 8, name: "fn_word_shl", depth: 1, fallible: false, run: |rt, image, args| xsh_8_fn_word_shl(rt, image, args.at(0).int(), args.at(1).int()).map(V::int) },
    Native { index: 9, name: "fn_word_shr", depth: 1, fallible: false, run: |rt, image, args| xsh_9_fn_word_shr(rt, image, args.at(0).int(), args.at(1).int()).map(V::int) },
    Native { index: 10, name: "fn_word_sar", depth: 1, fallible: false, run: |rt, image, args| xsh_10_fn_word_sar(rt, image, args.at(0).int(), args.at(1).int()).map(V::int) },
    Native { index: 11, name: "negated", depth: 1, fallible: false, run: |rt, image, args| xsh_11_negated(rt, image, args.at(0).bool()).map(V::bool) },
    Native { index: 12, name: "guarded", depth: 1, fallible: false, run: |rt, image, args| xsh_12_guarded(rt, image, args.at(0).bool(), args.at(1).int(), args.at(2).int()).map(V::bool) },
    Native { index: 13, name: "receiver_first", depth: 1, fallible: false, run: |rt, image, args| xsh_13_receiver_first(rt, image, args.at(0).int(), args.at(1).int()).map(V::int) },
    Native { index: 14, name: "argument_first_before_shift", depth: 1, fallible: false, run: |rt, image, args| xsh_14_argument_first_before_shift(rt, image, args.at(0).int(), args.at(1).int()).map(V::int) },
    Native { index: 15, name: "prepared_alpha", depth: 1, fallible: false, run: |rt, image, args| xsh_15_prepared_alpha(rt, image) },
    Native { index: 16, name: "prepared_beta", depth: 1, fallible: false, run: |rt, image, args| xsh_16_prepared_beta(rt, image) },
    Native { index: 17, name: "prepared_wire", depth: 1, fallible: false, run: |rt, image, args| xsh_17_prepared_wire(rt, image) },
    Native { index: 18, name: "prepared_compare", depth: 1, fallible: false, run: |rt, image, args| xsh_18_prepared_compare(rt, image, args.at(0)).map(V::bool) },
    Native { index: 19, name: "prepared_choice", depth: 1, fallible: false, run: |rt, image, args| xsh_19_prepared_choice(rt, image, args.at(0).bool()) },
    Native { index: 20, name: "prepared_match", depth: 1, fallible: false, run: |rt, image, args| xsh_20_prepared_match(rt, image).map(V::int) },
    Native { index: 21, name: "prepared_after_increment", depth: 1, fallible: false, run: |rt, image, args| xsh_21_prepared_after_increment(rt, image, args.at(0).int()) },
    Native { index: 22, name: "prepared_default", depth: 1, fallible: false, run: |rt, image, args| xsh_22_prepared_default(rt, image, args.at(0)) },
    Native { index: 27, name: "earlier", depth: 1, fallible: false, run: |rt, image, args| xsh_27_earlier(rt, image, args.at(0), args.at(1).int(), args.at(2).int()).map(V::bool) },
    Native { index: 28, name: "sort_run", depth: 2, fallible: false, run: |rt, image, args| xsh_28_sort_run(rt, image, args.at(0), args.at(1)) },
    Native { index: 29, name: "shard_order", depth: 3, fallible: false, run: |rt, image, args| xsh_29_shard_order(rt, image, args.at(0), args.at(1), args.at(2).int(), args.at(3).int()) },
    Native { index: 30, name: "bytes_cmp", depth: 1, fallible: false, run: |rt, image, args| xsh_30_bytes_cmp(rt, image, args.at(0), args.at(1)) },
    Native { index: 31, name: "bytes_probe", depth: 1, fallible: false, run: |rt, image, args| xsh_31_bytes_probe(rt, image, args.at(0), args.at(1).int()) },
    Native { index: 32, name: "bytes_literal_cmp", depth: 1, fallible: false, run: |rt, image, args| xsh_32_bytes_literal_cmp(rt, image) },
    Native { index: 33, name: "bytes_prepared_cmp", depth: 1, fallible: false, run: |rt, image, args| xsh_33_bytes_prepared_cmp(rt, image, args.at(0)) },
    Native { index: 34, name: "bytes_identity", depth: 1, fallible: false, run: |rt, image, args| xsh_34_bytes_identity(rt, image, args.at(0)) },
    Native { index: 38, name: "bit_dispatch_int", depth: 2, fallible: false, run: |rt, image, args| xsh_38_bit_dispatch_int(rt, image, args.at(0).int(), args.at(1).int(), args.at(2).int()) },
    Native { index: 39, name: "bit_dispatch_bool", depth: 2, fallible: false, run: |rt, image, args| xsh_39_bit_dispatch_bool(rt, image, args.at(0).int(), args.at(1).bool(), args.at(2).int(), args.at(3).int()) },
];
