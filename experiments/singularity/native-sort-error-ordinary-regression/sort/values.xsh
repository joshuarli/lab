pure case_sort_order(n: Int, text: Str) -> List[Int] {
  [2, 1] |> sort-by(desc: 10 / n > 0) { |item| item + 20 / n }
}
pure case_empty_sort(n: Int, text: Str) -> List[Int] {
  let items: List[Int] = []
  items |> sort-by(desc: 10 / n > 0) { |item| item + 20 / n }
}
print (json.encode(case_sort_order(1, "x"))?)
print (json.encode(case_empty_sort(1, "x"))?)
