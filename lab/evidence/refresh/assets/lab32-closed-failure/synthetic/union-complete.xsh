error Encode = OutOfRange(message: Str) | Misaligned(message: Str)
error Sequence = OutOfRange(message: Str) | BadSequence(message: Str)
error Foreign = OutOfRange(message: Str)
pure encode(flag: Int) -> Result[Int, Encode] {
  return Err(Encode.OutOfRange(message: "range")) when flag == 0
  return Err(Encode.Misaligned(message: "alignment")) when flag == 1
  Ok(flag)
}
pure sequence(flag: Int) -> Result[Int, Sequence] {
  return Err(Sequence.OutOfRange(message: "range")) when flag == 2
  return Err(Sequence.BadSequence(message: "sequence")) when flag == 3
  Ok(flag)
}
pure open_result(flag: Int) -> Result[Int, Error] { encode(flag) }
proc cleanup(flag: Int) [error] -> Result[Unit, Sequence] {
  let _ = sequence(flag)?
  Ok(())
}
pure both(flag: Int) -> Result[Int, Union[Encode, Sequence]] {
  let value = encode(flag)?
  Ok(sequence(value)?)
}
pure label(flag: Int) -> Str {
  match both(flag) {
    Ok(_) => "ok"
    Err(problem) => match problem {
      encoded is Encode => match encoded {
        Encode.OutOfRange {..} => "encode-range"
        Encode.Misaligned {..} => "alignment"
      }
      rejected is Sequence => match rejected {
        Sequence.OutOfRange {..} => "sequence-range"
        Sequence.BadSequence {..} => "bad-sequence"
      }
    }
  }
}
