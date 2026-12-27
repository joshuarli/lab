pure identity(value) { value }
let shared = identity
let integer: Int = shared(42)
let text: Str = shared("demo")
print $integer $text
