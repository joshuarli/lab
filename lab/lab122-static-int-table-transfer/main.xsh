use decoder
use literal_data

proc main(...argv: List[Bytes]) [fs, io, error] {
  let mode = argv[0] as Str
  assert mode == "reference" or mode == "decoded"
  let packed = mode == "decoded"
  let starts_blob = p"starts.i64le".read_bytes()?
  let parts_blob = p"parts.i64le".read_bytes()?
  guard let first = decoder.route(starts_blob, "3c16e958ed7872096fbb48872c5961257aa548969c3f7d7b17ee955c7363ef2e", literal_data.starts, packed) else { |reason| print $reason; assert false; return }
  guard let second = decoder.route(parts_blob, "c2faf0acec3d2a981700f6c39e13764e9372006fdf975016789b19fcbce8c10c", literal_data.parts, packed) else { |reason| print $reason; assert false; return }
  print ${json.encode(first)?}
  print ${json.encode(second)?}
}
