proc inspect(argv: List[Str], extra: List[Str]) [process, error] {
  run @ argv @ extra
  run.status @argv.tail
  let _ = spawn run @argv ?
}
