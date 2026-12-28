pure left_rows(n: Int) -> List[Int] {
  let rows = [[10, 11], [20, 21]]
  rows[n]
}
pure right_items(n: Int) -> List[Int] { [8 / n] }
proc main() [io] {
  let joined = left_rows(9) + right_items(0)
  print (joined.len())
}
