pure indexed(values: List[List[Int]], n: Int) -> Int {
  values[9][n / 0]
}
pure index_only(values: List[Int], n: Int) -> Int {
  values[n / 0]
}
proc main() {
  if args[0] == "base" {
    print f"{indexed([[11]], 3)}"
  } else {
    print f"{index_only([11], 3)}"
  }
}
main()
