pure list_right(n: Int) -> List[Int] { [n, n + 1] }
pure concat_right(left: List[Int], n: Int) -> List[Int] { left + list_right(n) }
pure concat_loop(left: List[Int], n: Int) -> List[Int] { left + [i for i in range(n)] }
pure word_right(text: Str) -> List[Str] { [text, text + "!"] }

proc main() [io] {
  var base = [1, 2]
  let original = base
  var made = concat_right(base, 3)
  print (made == [1, 2, 3, 4])
  base[0] = 9
  made[1] = 8
  print (original == [1, 2])
  print (base == [9, 2])
  print (made == [1, 8, 3, 4])
  var doubled = base + base
  doubled[0] = 99
  print (base == [9, 2])
  print (doubled == [99, 2, 9, 2])
  print (concat_loop([7], 3) == [7, 0, 1, 2])
  let empty: List[Int] = []
  print (empty + base == base)
  print (base + empty == base)
  let nullable_left: List[Int?] = [1, null]
  let nullable_right: List[Int?] = [null, 4]
  var nullable_join = nullable_left + nullable_right
  nullable_join[0] = null
  let expected_nullable_left: List[Int?] = [1, null]
  let expected_nullable_right: List[Int?] = [null, 4]
  let expected_nullable_join: List[Int?] = [null, null, null, 4]
  print (nullable_left == expected_nullable_left)
  print (nullable_right == expected_nullable_right)
  print (nullable_join == expected_nullable_join)
  var words = ["a"]
  let old_words = words
  var wide = words + word_right("b")
  words[0] = "z"
  wide[1] = "q"
  print (old_words == ["a"])
  print (words == ["z"])
  print (wide == ["a", "q", "b!"])
}
