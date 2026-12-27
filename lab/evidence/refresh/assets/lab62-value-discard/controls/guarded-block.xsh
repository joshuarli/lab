type Tag = {value: Int}
error Failure = Broken(message: Str)
proc publish(ok: Bool) -> Result[Tag, Failure] {
  print "publish"
  if ok { return Ok(Tag(value: 7)) }
  Err(Failure.Broken(message: "not published"))
}
proc commit(ok: Bool) -> Result[Unit, Failure] {
  print "commit"
  if ok { return Ok(()) }
  Err(Failure.Broken(message: "not committed"))
}
if false { let _ = publish(true)? }
print "after"
