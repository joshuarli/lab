
## Test-only ordered spelling and associated tag for the fixed-prefix oracle.
export type FixedProbeSpec = {text: Str, tag: Int}
## Return the tag of the first matching ordinary byte-prefix spelling, if any.
export pure fixed_probe(source: Str, at: Int, specs: List[FixedProbeSpec]) -> Int? {
  let typed = [Fixed(text: item.text, tag: item.tag) for item in specs]
  let result = fixed_at(source, at, typed)
  if let item = result { return item.tag }
  null
}
