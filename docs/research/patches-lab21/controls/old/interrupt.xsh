proc guarded_sleep() [io, time, error] {
  defer { eprint "cleanup" }
  io.write_stdout("READY\n")?
  time.sleep(30s)?
  print "UNEXPECTED"
}
guarded_sleep() when true
