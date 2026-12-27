proc test_condition() [io] -> Bool {
  print "condition"
  true
}

proc action() [io] { print "payload" }

proc failure_status() [process, error, io] {
  let status = run.status /bin/false
  if status {} else {
    action()
  }
}

if test_condition() { action() }

failure_status()
