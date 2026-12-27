proc guarded_sleep() [time, error, io] {
  defer { eprint "cleanup" }
  io.write_stdout("READY\n")?
  time.sleep(30s)?
  print "UNEXPECTED"
}

if true { guarded_sleep() }
