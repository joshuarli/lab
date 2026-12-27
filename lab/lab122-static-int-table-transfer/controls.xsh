use decoder
use literal_data

proc main() [fs, io, error] {
  assert decoder.decode(p"count.i64le".read_bytes()?, "755350011efa64b5cac2fd7e9431f6101536dd20eae3c0c11fa65200e6e01f6e") is Err("count")
  assert decoder.decode(p"empty.i64le".read_bytes()?, "9018b96d0ac6be97e5c7f349ce858b5fce57e0b60cff41df60c6ffd9e0d71e82") is Err("count")
  assert decoder.decode(p"highcount.i64le".read_bytes()?, "6b920d367a1cbf6f8dca71cf999f53e178314da3542a9aae725e848607f629cf") is Err("count")
  assert decoder.decode(p"magic.i64le".read_bytes()?, "2667a9d9cfe0debda31ae51d109e89f148cb819899328a20a96e217987aadcb8") is Err("header")
  assert decoder.decode(p"short.i64le".read_bytes()?, "d904faba6af2993a30b8a84db1123e16a1ae3c15a947d829243598df46f278c2") is Err("size")
  assert decoder.decode(p"short_valid_shape.i64le".read_bytes()?, "e28422a05e97e769cdb5eebf516c7ff94e138deb96b43c3d90a2a64b028ed806") is Err("count")
  assert decoder.decode(p"tamper.i64le".read_bytes()?, "3c16e958ed7872096fbb48872c5961257aa548969c3f7d7b17ee955c7363ef2e") is Err("digest")
  assert decoder.decode(p"trailing.i64le".read_bytes()?, "8b39e588e6a0590b08c3be92422a9fadae89070b4ccdbe3181c5e6514258bcad") is Err("shape")
  assert decoder.decode(p"truncated.i64le".read_bytes()?, "c59abf187686f896655bce4117771467f0b80d308eb77121715a403e749fd5cd") is Err("shape")
  guard let signed = decoder.decode(p"signed.i64le".read_bytes()?, "ca6e093e686306398da7d9fd75fe78713eeb917ec85f860f674de0fc14f806a8") else { |reason| print $reason; assert false; return }
  assert signed == [-9223372036854775807 - 1, 9223372036854775807, -1, 0, 1, -2, 2, -128, 127, -32768, 32767, -4294967296, 4294967296, -9223372036854775807, 65536, -65536]
  assert decoder.checked_index(signed, -1) == null
  assert decoder.checked_index(signed, -9223372036854775807 - 1) == null
  assert decoder.checked_index(signed, 16) == null
  assert decoder.checked_index(signed, 9223372036854775807) == null
  assert decoder.checked_index(signed, 0) == -9223372036854775807 - 1
  assert decoder.checked_index(signed, 15) == -65536
  assert signed[-1] == -65536
  var changed = signed
  let alias = changed
  changed[0] = 77
  assert alias[0] == -9223372036854775807 - 1
  assert changed[0] == 77
  assert alias[-1] == -65536
  let typed: Any = signed
  assert typed.require(List[Int]) is Ok(_)
  let mixed_list: List[Any] = [1, "x"]
  let mixed: Any = mixed_list
  assert mixed.require(List[Int]) is Err(_)
  let nullable_list: List[Int?] = [1, null]
  let nullable: Any = nullable_list
  assert nullable.require(List[Int]) is Err(_)
  print "static i64 controls ok"
}
