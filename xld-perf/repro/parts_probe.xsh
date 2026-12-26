##! Measures how appending to a List[Bytes] and concatenating it scales.
##! Usage: xsh parts_probe.xsh -- N [append|spread]
##! append uses `parts += [piece]`; spread uses `parts = parts + [piece]`.

proc main() {
  let n = if args.is_empty() { 1000 } else { args[0] as Int }
  let mode = if args.len() > 1 { args[1] } else { "append" }
  let piece = b"0123456789abcdef"
  var parts: List[Bytes] = []
  for i in range(n) {
    if mode == "spread" { parts = parts + [piece] } else { parts += [piece] }
  }
  let joined = bytes.concat(parts)
  print f"n={n} len={joined.len()} first={joined.byte_at(0) ?? 0}"
}

main()
