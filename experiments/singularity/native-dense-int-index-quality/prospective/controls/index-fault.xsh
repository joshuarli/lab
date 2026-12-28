pure indexed(values: List[Int], index: Int) -> Int {
  values[index]
}
proc main() {
  let index = args[0] as Int
  let values: List[Int] = if args[1] == "empty" { [] } else { [11, 22, 33] }
  print f"{indexed(values, index)}"
}
main()
