proc sink(...items: List[Str]) [io] { print (items.len()) }
proc examine(argv: List[Str], extra: List[Str]) [process, io, error] {
  run @(argv) @(extra)
  run.status @(argv).tail
  let xs = [@(argv), @(extra)]
  sink(@(argv))
  let ys = collect { yield @(extra) }
  run /bin/echo "literal @argv" # @extra
  let _ = spawn run @(argv) ?
}
