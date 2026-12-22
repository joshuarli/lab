##! Small examples of pure conversions.

## Read the numeric part of a release label.
export pure release(label: Str) -> Int? {
  const tag = rx"^v([0-9]+)$"
  if tag.matches(label) {
    if let Ok(number) = tag.captures(label)[1].parse_int() {
      return number
    }
  }
  null
}

## Order nonnegative measurements by whole units.
export pure buckets(samples: List[Float]) -> List[Int] {
  var values: List[Int] = []
  for sample in samples {
    if let Ok(number) = sample.floor() {
      values += [number]
    }
  }
  values |> sort()
}
