type Count = {major: Int, minor: Int}
type Run = {byte: Int, count: Count, character_class: Str}
const ZERO = {major: 0, minor: 0}
pure compare(a: Count, b: Count) -> Int {
  if a.major < b.major or (a.major == b.major and a.minor < b.minor) { -1 } else if a == b { 0 } else { 1 }
}

pure add(a: Count, b: Count) -> Count {
  let minor = a.minor + b.minor
  {major: a.major + b.major + minor / 1000000000, minor: minor % 1000000000}
}

pure subtract(a: Count, b: Count) -> Count {
  let borrow = if a.minor < b.minor { 1 } else { 0 }
  {major: a.major - b.major - borrow, minor: a.minor - b.minor + borrow * 1000000000}
}

pure total(runs: List[Run]) -> Count {
  var size = ZERO
  for item in runs { size = add(size, item.count) }
  size
}

pure contains(runs: List[Run], byte: Int) -> Bool {
  for item in runs { return true when item.byte == byte }
  false
}

pure value_at(runs: List[Run], position: Count) -> Int {
  var start = ZERO
  for item in runs {
    let end = add(start, item.count)
    return item.byte when compare(position, end) < 0
    start = end
  }
  runs[-1].byte
}
