## Independent typed whole-Object and exact error comparison of isolated modules.
use src.elf.lab42_old as old
use src.elf.lab42_fast as fast
use src.contracts.request
use src.contracts.failure
use tests.elf.build

pure overwrite(data: Bytes, at: Int, replacement: Bytes) -> Bytes {
  bytes.concat([data.slice(0, length: at), replacement, data.slice(at + replacement.len())])
}

pure control_row() -> Bytes {
  bytes.concat([build.le(4294967295, 4), build.le(16909060, 4), build.le(-1, 8), build.le(123456789, 8), build.le((-9223372036854775807 - 1), 8), build.le(9223372036854775807, 8), build.le(4294967295, 4), build.le(2309737967, 4), build.le(81985529216486895, 8), build.le(-2, 8)])
}

proc main() [io, error] {
  let row = control_row()
  assert row.len() == 64
  let expected = [4294967295,16909060,-1,(-9223372036854775807 - 1),9223372036854775807,4294967295,2309737967,81985529216486895,-2]
  assert old.lab42_header_fields("word", row, 0)? == expected
  assert fast.lab42_header_fields("word", row, 0)? == expected
  let padded = bytes.concat([b"\xff\x00",row,b"\xaa"])
  assert old.lab42_header_fields("padded", padded, 2)? == expected
  assert fast.lab42_header_fields("padded", padded, 2)? == expected
  for n in range(64) {
    let data = row.slice(0, length: n)
    let a = old.lab42_header_fields("short", data, 0)
    let b = fast.lab42_header_fields("short", data, 0)
    assert a == b and a is Err(failure.LinkError.Malformed {..})
  }
  for at in [(-9223372036854775807 - 1),-1,1,63,64,9223372036854775807] {
    let a = old.lab42_header_fields("offset", row, at)
    let b = fast.lab42_header_fields("offset", row, at)
    assert a == b and a is Err(failure.LinkError.Malformed {..})
  }
  print "direct complete header words, 64 truncations and 6 invalid offsets exact"
  for extended in [false,true] {
    let built = build.file(build.sample_spec(extended)).data
    let a = old.parse("sample", built, request.Limits())
    let b = fast.parse("sample", built, request.Limits())
    assert a == b and a is Ok(_)
    for bad in [b"", built.slice(0,length: 63), built.slice(0,length: built.len()-1), overwrite(built,40,build.le(-1,8)), overwrite(built,40,build.le(9223372036854775807,8)), overwrite(built,58,build.le(63,2))] {
      let x = old.parse("bad", bad, request.Limits())
      let y = fast.parse("bad", bad, request.Limits())
      assert x == y and x is Err(_)
    }
  }
  print "ordinary/extended sample full results and 12 exact malformed objects"
  var accepted = 0
  for arg in args {
    let path = Path(arg)
    let data = path.read_bytes()?
    let a = old.parse(path.name(), data, request.Limits())
    let b = fast.parse(path.name(), data, request.Limits())
    assert a == b, path.name()
    assert a is Ok(_), path.name()
    accepted += 1
    print path.name()
  }
  assert accepted == 64
  print "64 exact complete typed Object results"
}
