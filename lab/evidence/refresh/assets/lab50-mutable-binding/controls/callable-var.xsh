pure identity(value) { value }
var shared = identity
let integer: Int = shared(42)
let text: Str = shared("demo")
print $integer $text
