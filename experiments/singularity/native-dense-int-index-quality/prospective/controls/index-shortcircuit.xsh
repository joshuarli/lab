pure guarded(values: List[Int], n: Int) -> Bool {
  n >= 0 and n < values.len() and values[n] > 0
}
proc main() {
  let values: List[Int] = [11, 22, 33]
  print f"{guarded(values, -1)} {guarded(values, 0)} {guarded(values, 2)} {guarded(values, 3)}"
}
main()
