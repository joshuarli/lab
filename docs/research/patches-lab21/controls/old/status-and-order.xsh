proc test_condition() [io] -> Bool {
  print "condition"
  true
}
proc action() [io] { print "payload" }
proc failure_status() [process, io, error] {
  let status = run.status /bin/false
  action() unless status
}
action() when test_condition()
failure_status()
