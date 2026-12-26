##! Iteration cost for shared lists: construction alone vs a for loop over it.
##! Usage: xsht runtime-stats --json out.json for_loop_probe.xsh -- len|for N

proc main() {
  let mode = if args.is_empty() { "len" } else { args[0] }
  let n = if args.len() > 1 { args[1] as Int } else { 1000000 }
  let xs = [i for i in range(n)]
  var total = xs.len()
  if mode == "for" {
    var sum = 0
    for x in xs { sum += x }
    total += sum
  }
  print f"total={total}"
}
main()
