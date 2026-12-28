pure indexed(values: List[Int], index: Int) -> Int {
  values[index]
}
proc main() {
  var values: List[Int] = [11, 22, 33]
  let alias = values
  values[0] = 91
  print f"{indexed(alias, 0)} {indexed(alias, 2)} {indexed(values, 0)} {indexed([7], 0)}"
}
main()
