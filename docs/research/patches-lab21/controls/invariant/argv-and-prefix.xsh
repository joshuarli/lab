let out = run.capture --text /bin/echo when unless
print $out.stdout
print "when" "unless"
pure chosen(c: Bool) -> Int { return if c { 1 } else { 2 } }
pure guarded(x: Int) -> Result[Int, Error] {
  guard x > 0 else { fail "bad input" }
  Ok(x)
}
let value = match chosen(true) {
  1 if true => "guarded"
  else => "other"
}
print $value
print ([x for x in [1, 2, 3] if x > 1].len())
print (guarded(1)?)
