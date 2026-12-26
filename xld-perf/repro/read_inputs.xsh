##! Reads every object listed in a fixture manifest and sums its byte length.
##! Usage: xsh read_inputs.xsh -- MANIFEST OBJECTS_DIR
##! Measures the raw file read floor without ELF parsing.

proc main() {
  if args.len() < 2 { fail "usage: read_inputs.xsh -- MANIFEST OBJECTS_DIR" }
  let manifest = args[0]
  let objects = args[1]
  var total = 0
  var files = 0
  for line in fp"{manifest}".lines()? {
    if line.is_empty() or line.starts_with("#") { continue }
    let fields = line.split("\t")
    if fields.len() < 4 or fields[0] != "obj" { continue }
    let path = f"{objects}/{fields[1]}"
    let data = fp"{path}".read_bytes()?
    total += data.len()
    files += 1
  }
  print f"files={files} bytes={total}"
}

main()
