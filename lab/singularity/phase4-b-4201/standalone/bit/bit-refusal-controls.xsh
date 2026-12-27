type Small = Int range 0..=9
pure unsigned_receiver(a: UInt, b: Int) -> Int { a.word_and(b) }
pure unsigned_operand(a: Int, b: UInt) -> Int { a.word_and(b) }
pure bounded_receiver(a: Small, b: Int) -> Int { a.word_and(b) }
pure unrelated_float(a: Int) -> Float { a.float() }
