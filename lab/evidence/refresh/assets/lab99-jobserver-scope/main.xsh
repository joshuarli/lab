##! Exact Buildlib d2cf4d149c source helper bodies; private fixture only.
pure completed_index_key(index: Int) -> Str {
  f"{index}"
}

proc put_tokens(pool: Path, count: Int) {
  pool.write("+".repeat(count)?) when count > 0
}

proc unanswered(requests: List[ProcessHandle], arrived: Map[Bool]) -> List[ProcessHandle] {
  collect {
    for index, request in requests {
      yield request unless arrived.get(completed_index_key(index)) ?? false
    }
  }
}

# A request may take its token just before it is stopped, and that token would be lost. So each one gets a token and hands it back.
proc return_tokens(pool: Path, held: Int, requests: List[ProcessHandle]) [fs, process, error] -> Result[Unit, Error] {
  put_tokens(pool, held)?
  var waiting = requests
  while ! waiting.is_empty() {
    var arrived: Map[Bool] = {}
    for row in process.wait_ready(waiting)? {
      arrived[completed_index_key(row.index)] = true
    }
    put_tokens(pool, arrived.len())?
    waiting = unanswered(waiting, arrived)
  }
}

error TaskFailure = Failed(message: Str)
type Ticket = {handle: ProcessHandle}
type Context = {root: Path, bin: Path, script: Path}
proc start(c: Context, role: Str) [fs, process, error] -> Result[ProcessHandle, Error] {
  Ok(spawn process.command_argv(c.bin, [c.bin.display(), c.script.display(), "--", role, c.root.display()],
    cwd: c.root, stdin: p"/dev/null", stdout: p"/dev/null", stderr: p"/dev/null")?)
}
proc marker(c: Context, name: Str) [fs, time, error] -> Result[Unit, Error] {
  for _ in range(500) {
    return Ok() when (c.root / name).exists()?
    time.sleep(10ms)?
  }
  Err(TaskFailure.Failed(message: "owned marker timeout"))
}
proc returned_ticket(c: Context) [fs, process, error] -> Result[Ticket, Error] {
  let reader = start(c, "reader")?
  Ok(Ticket(handle: reader))
}
proc returned_tickets(c: Context) [fs, process, error] -> Result[List[Ticket], Error] {
  let ticket = returned_ticket(c)?
  Ok([ticket])
}
proc live(h: ProcessHandle) [process, error] -> Bool {
  process.kill(h.pid, signal: "0") is Ok(_)
}
proc gone(h: ProcessHandle) [process, error] -> Bool {
  match process.kill(h.pid, signal: "0") {
    Err(e) => e.errno == 3
    Ok(_) => false
  }
}
proc confirm_peer(peer: ProcessHandle, reader: ProcessHandle) [process, error] {
  assert gone(peer), "peer still alive"
  assert live(reader), "borrowed token reader unexpectedly consumed"
  print "peer-reaped reader-live"
}
proc fail_child(c: Context) [fs, process, error] -> Result[Unit, Error] {
  let failure = start(c, "failure")?
  let status = wait failure?
  assert status.exit_code()? == 7
}
proc return_reader(c: Context, reader: ProcessHandle) [fs, process, error] -> Result[Unit, Error] {
  let alias = reader
  (c.root / "reader-release").write("release")?
  return_tokens(c.root / "pool", 0, [reader])?
  assert (c.root / "reader-done").exists()?
  assert gone(reader)
  assert wait alias is Err(_)
  alias.cancel()?
  print "reader-drained alias-consumed cancel-idempotent"
}
proc explicit(c: Context) [fs, process, time, error] -> Result[Unit, Error] {
  defer { print "outer-defer" }
  errdefer { print "outer-errdefer" }
  var tickets: List[Ticket] = []
  {
    tickets = returned_tickets(c)?
  }
  let reader = tickets[0].handle
  marker(c, "reader-ready")?
  assert live(reader)
  let peer = start(c, "peer")?
  marker(c, "peer-ready")?
  fail_child(c)?
  # Mirrors the actual failure branch's explicit uncompleted worker cancel.
  for handle in [peer] {
    match handle.cancel() { Ok(_) => {} Err(_) => {} }
  }
  confirm_peer(peer, reader)
  return_reader(c, reader)?
  Err(TaskFailure.Failed(message: "fixture worker failed"))
}
proc owned_peer(c: Context, reader: ProcessHandle) [fs, process, time, error] -> Result[Unit, Error] {
  let peer = start(c, "peer")?
  defer confirm_peer(peer, reader)
  marker(c, "peer-ready")?
  fail_child(c)?
  Err(TaskFailure.Failed(message: "fixture worker failed"))
}
proc deadline_peer(c: Context, reader: ProcessHandle) [fs, process, time, error] -> Result[Unit, Error] {
  let result = within 2s {
    let peer = start(c, "peer")?
    defer confirm_peer(peer, reader)
    marker(c, "peer-ready")?
    time.sleep(5s)?
  }
  result
}
proc separated(c: Context, deadline: Bool) [fs, process, time, error] -> Result[Unit, Error] {
  defer { print "outer-defer" }
  errdefer { print "outer-errdefer" }
  var tickets: List[Ticket] = []
  {
    tickets = returned_tickets(c)?
  }
  let reader = tickets[0].handle
  marker(c, "reader-ready")?
  assert live(reader)
  let failure = if deadline { deadline_peer(c, reader) } else { owned_peer(c, reader) }
  assert failure is Err(_)
  return_reader(c, reader)?
  failure
}
proc wrong(c: Context) [fs, process, time, error] -> Result[Unit, Error] {
  defer { print "outer-defer" }
  errdefer { print "outer-errdefer" }
  let reader = returned_tickets(c)?[0].handle
  marker(c, "reader-ready")?
  let peer = start(c, "peer")?
  defer {
    assert gone(peer)
    assert gone(reader)
    print "coowned-peer-reader-reaped"
  }
  marker(c, "peer-ready")?
  fail_child(c)?
  Err(TaskFailure.Failed(message: "fixture worker failed"))
}
proc count_tokens(pool: Path) [fs, process, error] -> Result[Int, Error] {
  pool.write("+")?
  let count = (run.bytes /bin/dd if=$pool bs=64 count=1 2> /dev/null).len() - 1
  pool.write("+".repeat(count)?) when count > 0
  count
}
proc foreign(c: Context) [fs, process, time, error] {
  let parent = start(c, "sibling")?
  marker(c, "sibling-ready")?
  let results = [1, 2] |> par-map(jobs: 2) { |_|
    let local = spawn run /bin/true ?
    let rejected_wait = wait parent is Err(_)
    let rejected_cancel = parent.cancel(kill_after: 0ms) is Err(_)
    let rejected_list = wait [parent] is Err(_)
    let rejected_any = process.wait_any([parent]) is Err(_)
    let rejected_ready = process.wait_ready([parent]) is Err(_)
    let rejected_timeout = process.wait_timeout([parent], 0ms) is Err(_)
    let local_status = wait local?
    rejected_wait and rejected_cancel and rejected_list and rejected_any and rejected_ready and rejected_timeout and local_status.ok
  }
  assert results == [true, true]
  assert live(parent)
  print "foreign-refused local-completed outer-live"
  parent.cancel()?
}
proc main(mode: Str, root: Path, bin: Path, script: Path) [fs, process, time, net, error] {
  let c = Context(root: root, bin: bin, script: script)
  if mode == "foreign" {
    foreign(c)
    return
  }
  let pool = root / "pool"
  fs.mkfifo(pool, 0o600)?
  let rd = unix.open_fd(pool, nonblock: true)?
  defer unix.close_fd(rd)
  let wr = unix.open_fd(pool, write: true, nonblock: true)?
  defer unix.close_fd(wr)
  pool.write("+")?
  let sibling = start(c, "sibling")?
  marker(c, "sibling-ready")?
  let result = match mode {
    "explicit" => explicit(c)
    "split" => separated(c, false)
    "deadline" => separated(c, true)
    "wrong" => wrong(c)
    else => Err(TaskFailure.Failed(message: "unknown case"))
  }
  match result {
    Err(problem) => {
      if mode == "deadline" {
        assert "did not finish within 2s" in problem.message, problem.message
      } else {
        assert problem is TaskFailure.Failed
        assert problem.message == "fixture worker failed"
      }
    }
    Ok(_) => fail "missing primary failure"
  }
  let count = count_tokens(pool)?
  assert count == (if mode == "wrong" { 0 } else { 1 })
  assert (root / "token").read_text()? == "+"
  assert !(root / "peer-late").exists()?
  assert (root / "reader-done").exists()? == (mode != "wrong")
  assert live(sibling)
  print (f"tokens={count} primary={if mode == "deadline" { "deadline" } else { "fixture worker failed" }} sibling-live")
  sibling.cancel()?
}
