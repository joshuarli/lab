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

