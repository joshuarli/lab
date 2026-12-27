type Count = {major: Int, minor: Int}
pure add(a: Count, b: Count) -> Count {
  let minor = a.minor + b.minor
  {major: a.major + b.major + minor / 1000000000, minor: minor % 1000000000}
}
