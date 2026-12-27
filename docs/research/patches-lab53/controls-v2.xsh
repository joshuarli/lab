error RowError = Partial(size: Int)

pure rows(view: Bytes) -> Result[List[Int?], RowError] {
  let n = view.len()
  if n % 4 != 0 { return Err(RowError.Partial(n)) }
  [bytes.read_le(view, 2, offset: i * 4 + 2) for i in range(n / 4)]
}

proc read_after_rebind(data: Bytes) {
  var view = data[1..9]
  let n = view.len()
  view = data[1..5]
  let seen = [bytes.read_le(view, 2, offset: i * 4 + 2) for i in range(n / 4)]
  let expected: List[Int?] = [1027, null]
  assert seen == expected
  assert bytes.read_le(data[2..6], 2, offset: 0) == 770
  print "stale-view: [1027,null]; equal-length shift: 770"
}

proc overflow(at: Int) {
  defer { print "cleanup" }
  print "before"
  let _ = bytes.read_le(b"x", 1, offset: at + 1)
  print "unreachable"
}

let data = b"\xaa\x01\x02\x03\x04\x05\x06\x07\x08\xbb"
match args[0] {
  "valid" => {
    let expected: List[Int?] = [1027, 2055]
    assert rows(data[1..9])? == expected
    assert rows(b"")? == []
    assert bytes.read_le(b"\xff\xff\xff\xff\xff\xff\xff\xff", 8) == -1
    assert bytes.read_signed(b"\xff", 0, 1, "little") == -1
    print "rows: 1027,2055; empty; signed"
  }
  "partial" => {
    match rows(data[1..6]) {
      Err(failure) => {
        if failure is RowError.Partial { assert failure.size == 5; print "partial: 5" }
        else { assert false }
      }
      else => { assert false }
    }
  }
  "stale" => { read_after_rebind(data) }
  "invalid" => {
    assert bytes.read_le(data, 3) == null
    assert bytes.read_le(data, 1, offset: -1) == null
    assert bytes.read_le(data, 1, offset: 9223372036854775807) == null
    assert bytes.read_le(data[1..5], 2, offset: 3) == null
    assert [i for i in range(-2)] == [0, -1]
    print "invalid width/offset; descending range"
  }
  "fault" => { overflow(9223372036854775807) }
  else => { assert false }
}
