proc inspect(argv: List[Str]) [process, io, error] {
  print @argv
  sink @argv
  run /bin/echo > @argv
  run FOO=@argv /bin/echo
  run @argv | run /bin/echo @argv
}
