pure identity(value) { value }
pure twice(value: Int) -> Int { value * 2 }
var shared: pure(value: Int) -> Int = identity
print (shared(3))
shared = twice
print (shared(3))
