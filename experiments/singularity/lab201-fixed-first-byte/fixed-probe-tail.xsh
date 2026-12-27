
export pure fixed_probe(source: Str, at: Int, specs: List[{text: Str, tag: Int}]) -> Int? {
  let typed = [Fixed(text: item.text, tag: item.tag) for item in specs]
  let result = fixed_at(source, at, typed)
  if let item = result { return item.tag }
  null
}
