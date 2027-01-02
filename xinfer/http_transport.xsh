##! Native HTTP/1.1 + SSE transport for the xinfer server: pure connection state machine, cooperative hub and live listener.

use net
use memory
use prefix_cache
use server

const max_head = 65536
const max_body = 8388608

type Header = {name: Str, value: Str}

type RequestHead = {consumed: Int, headers: List[Header], method: Str, target: Str, version: Str}

## One HTTP connection: buffered input, pending output and active chat request.
export type Conn = {
  id: Str,
  inbuf: Bytes,
  outbuf: Bytes,
  active: Str?,
  stream: Bool,
  keep_alive: Bool,
  closed: Bool,
  peer_closed: Bool,
  reported: Bool,
}

## Bytes produced for one connection in a hub step and whether it closed.
export type Emit = {id: Str, data: Bytes, closed: Bool}

## The cooperative server state: one server, its connections and an optional prefix-cache session.
export type Hub = {server: server.Server, conns: List[Conn], next_id: Int, guard: memory.State?,
                   session: prefix_cache.Session?}

## One hub step: the next hub and each connection's new output.
export type Step = {hub: Hub, emits: List[Emit]}

## The live listener report: bound port, completed chats and hub steps run.
export type ServeReport = {port: Int, chats: Int, steps: Int, guard_samples: Int, guard_limited: Int}

type ModelCard = {id: Str, object: Str, created: Int, owned_by: Str}
type ModelList = {object: Str, data: List[ModelCard]}
type HealthDoc = {status: Str}
type ConnWork = {hub: Hub, conn: Conn}
type HeadOutcome = {hub: Hub, conn: Conn, done: Bool}
type Live = {id: Str, sock: TcpConnection}

proc encode_or_empty(value: Any) -> Str {
  match json.encode(value) {
    Ok(text) => text,
    Err(_) => "",
  }
}

proc header_value(headers: List[Header], want: Str) -> Str? {
  for header in headers {
    if header.name.lower() == want {
      return header.value
    }
  }
  null
}

proc request_path(target: Str) -> Str {
  if let index = target.find("?") {
    target.byte_slice(0, index)
  } else {
    target
  }
}

proc request_keep_alive(version: Str, connection: Str) -> Bool {
  let lowered = connection.trim().lower()
  if lowered == "close" {
    return false
  }
  if version == "HTTP/1.1" {
    return true
  }
  lowered == "keep-alive"
}

proc reason_phrase(status: Int) -> Str {
  if status == 200 {
    "OK"
  } else if status == 400 {
    "Bad Request"
  } else if status == 404 {
    "Not Found"
  } else if status == 405 {
    "Method Not Allowed"
  } else if status == 411 {
    "Length Required"
  } else if status == 413 {
    "Payload Too Large"
  } else if status == 431 {
    "Request Header Fields Too Large"
  } else if status == 500 {
    "Internal Server Error"
  } else {
    "Error"
  }
}

proc json_response(status: Int, body: Str, keep_alive: Bool) -> Bytes {
  let payload = bytes.from_text(body)
  let connection = if keep_alive { "keep-alive" } else { "close" }
  let head = "HTTP/1.1 " + f"{status}" + " " + reason_phrase(status)
    + "\r\nContent-Type: application/json\r\nContent-Length: " + f"{payload.len()}"
    + "\r\nConnection: " + connection + "\r\n\r\n"
  bytes.concat([bytes.from_text(head), payload])
}

proc error_response(status: Int, code: Str, keep_alive: Bool) -> Bytes {
  json_response(status, server.error_document(code), keep_alive)
}

proc sse_head() -> Bytes {
  bytes.from_text("HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nCache-Control: no-cache\r\nConnection: close\r\n\r\n")
}

proc conn_new(id: Str) -> Conn {
  Conn(id: id, inbuf: b"", outbuf: b"", active: null, stream: false, keep_alive: true,
       closed: false, peer_closed: false, reported: false)
}

proc conn_append(conn: Conn, data: Bytes) -> Conn {
  var c = conn
  c.outbuf = bytes.concat([c.outbuf, data])
  c
}

proc reject_close(hub: Hub, conn: Conn, status: Int, code: Str) -> HeadOutcome {
  var c = conn_append(conn, error_response(status, code, false))
  c.inbuf = b""
  c.closed = true
  HeadOutcome(hub: hub, conn: c, done: true)
}

proc reject_after(hub: Hub, conn: Conn, rest: Bytes, status: Int, code: Str,
                  keep: Bool) -> HeadOutcome {
  let connection_keep = keep and !conn.peer_closed
  var c = conn_append(conn, error_response(status, code, connection_keep))
  c.inbuf = rest
  if !connection_keep {
    c.closed = true
  }
  HeadOutcome(hub: hub, conn: c, done: true)
}

proc content_length(headers: List[Header]) -> Result[Int, Error] {
  let raw = header_value(headers, "content-length")
  if raw == null {
    return Err(error.failure("length-required"))
  }
  let text = raw ?? ""
  match text.trim().parse_int() {
    Err(_) => Err(error.failure("content-length")),
    Ok(value) => {
      if value < 0 {
        Err(error.failure("content-length"))
      } else {
        Ok(value)
      }
    }
  }
}

proc handle_head(hub: Hub, conn: Conn, head: RequestHead) -> Result[HeadOutcome, Error] {
  var h = hub
  var c = conn
  let path = request_path(head.target)
  let connection = header_value(head.headers, "connection") ?? ""
  let keep = request_keep_alive(head.version, connection)

  if path == "/health" or path == "/v1/health" {
    if head.method != "GET" {
      return Ok(reject_close(h, c, 405, "method-not-allowed"))
    }
    let rest = c.inbuf[head.consumed..]
    let connection_keep = keep and !c.peer_closed
    c.inbuf = rest
    c = conn_append(c, json_response(200, encode_or_empty(HealthDoc(status: "ok")), connection_keep))
    if !connection_keep {
      c.closed = true
    }
    return Ok(HeadOutcome(hub: h, conn: c, done: true))
  }

  if path == "/v1/models" {
    if head.method != "GET" {
      return Ok(reject_close(h, c, 405, "method-not-allowed"))
    }
    let rest = c.inbuf[head.consumed..]
    let connection_keep = keep and !c.peer_closed
    let doc = ModelList(object: "list",
      data: [ModelCard(id: h.server.model, object: "model", created: 0, owned_by: "xinfer")])
    c.inbuf = rest
    c = conn_append(c, json_response(200, encode_or_empty(doc), connection_keep))
    if !connection_keep {
      c.closed = true
    }
    return Ok(HeadOutcome(hub: h, conn: c, done: true))
  }

  if path == "/v1/chat/completions" {
    if head.method != "POST" {
      return Ok(reject_close(h, c, 405, "method-not-allowed"))
    }
    if let encoding = header_value(head.headers, "transfer-encoding") {
      if encoding.trim().lower() != "identity" {
        return Ok(reject_close(h, c, 400, "transfer-encoding"))
      }
    }
    let length = match content_length(head.headers) {
      Err(e) => {
        let status = if e.message == "length-required" { 411 } else { 400 }
        return Ok(reject_close(h, c, status, e.message))
      },
      Ok(value) => value
    }
    if length > max_body {
      return Ok(reject_close(h, c, 413, "body-too-large"))
    }
    let rest = c.inbuf[head.consumed..]
    if rest.len() < length {
      return Ok(HeadOutcome(hub: h, conn: c, done: false))
    }
    let body_bytes = rest[0..length]
    let after = rest[length..]
    let text = match body_bytes.utf8() {
      Err(_) => {
        return Ok(reject_after(h, c, after, 400, "request-json", keep))
      },
      Ok(value) => value
    }
    let request = match server.parse_server_request(h.server, text) {
      Err(e) => {
        return Ok(reject_after(h, c, after, 400, e.message, keep))
      },
      Ok(value) => value
    }
    if request.model != h.server.model {
      return Ok(reject_after(h, c, after, 404, "request-model", keep))
    }
    let id = f"r{h.next_id}"
    if let session = h.session {
      let submitted = match prefix_cache.session_submit(session, id, text, h.server.cfg,
                                                       h.server.device) {
        Err(e) => {
          return Ok(reject_after(h, c, after, 400, e.message, keep))
        },
        Ok(value) => value
      }
      h.session = submitted
      h.server = submitted.server
    } else {
      let submitted = match server.submit(h.server, id, text) {
        Err(e) => {
          return Ok(reject_after(h, c, after, 400, e.message, keep))
        },
        Ok(value) => value
      }
      h.server = submitted
    }
    h.next_id += 1
    var next = c
    next.inbuf = after
    if request.stream {
      next.outbuf = bytes.concat([next.outbuf, sse_head()])
      next.active = id
      next.stream = true
      next.keep_alive = false
    } else {
      next.active = id
      next.stream = false
      next.keep_alive = keep
    }
    return Ok(HeadOutcome(hub: h, conn: next, done: true))
  }

  Ok(reject_close(h, c, 404, "not-found"))
}

proc pump_conn(hub: Hub, conn: Conn) -> Result[ConnWork, Error] {
  var h = hub
  var c = conn
  var progress = true
  while progress and !c.closed and c.active == null and c.inbuf.len() > 0 {
    progress = false
    match net.parse_request_head(c.inbuf) {
      Err(NetError.HeadTooLarge {message}) => {
        let outcome = reject_close(h, c, 431, "head-too-large")
        h = outcome.hub
        c = outcome.conn
      },
      Err(NetError.MalformedHead {message}) => {
        let outcome = reject_close(h, c, 400, "malformed-head")
        h = outcome.hub
        c = outcome.conn
      },
      Err(_) => {
        let outcome = reject_close(h, c, 400, "bad-request")
        h = outcome.hub
        c = outcome.conn
      },
      Ok(value) => {
        if let head = value {
          let outcome = handle_head(h, c, head)?
          h = outcome.hub
          c = outcome.conn
          progress = outcome.done
        } else if c.inbuf.len() > max_head {
          let outcome = reject_close(h, c, 431, "head-too-large")
          h = outcome.hub
          c = outcome.conn
        }
      }
    }
  }
  Ok(ConnWork(hub: h, conn: c))
}

proc deliver_event(conns: List[Conn], event: server.OutEvent) -> List[Conn] {
  var out: List[Conn] = []
  for conn in conns {
    var c = conn
    var matched = false
    if let active = conn.active {
      if active == event.id {
        matched = true
      }
    }
    if matched {
      if c.stream {
        c.outbuf = bytes.concat([c.outbuf, bytes.from_text(event.frame)])
        if event.frame == "data: [DONE]\n\n" {
          c.active = null
          c.closed = true
        }
      } else if event.final {
        let status = if event.frame.find("server_error") != null { 500 } else { 200 }
        let connection_keep = c.keep_alive and !c.peer_closed
        c.outbuf = bytes.concat([c.outbuf, json_response(status, event.frame, connection_keep)])
        c.active = null
        if !connection_keep {
          c.closed = true
        }
      }
    }
    out += [c]
  }
  out
}

proc conn_matches(conns: List[Conn], id: Str) -> Bool {
  for conn in conns {
    if conn.id == id {
      return true
    }
  }
  false
}

## Create a hub with no connections around a configured server.
export proc hub_new(srv: server.Server) -> Hub {
  Hub(server: srv, conns: [], next_id: 0, guard: null, session: null)
}

## Attach a prefix-cache store: hub submissions restore matched prefixes and ticks commit
## completed requests' blocks.
export proc hub_cached(hub: Hub, store: prefix_cache.Store) -> Hub {
  var h = hub
  let session = prefix_cache.session_start(store, h.server)
  h.session = session
  h
}

# Keep the prefix-cache session's server equal to the hub's server after changes made
# outside the session driver.
proc hub_session_sync(hub: Hub) -> Hub {
  var h = hub
  if let session = h.session {
    var synced = session
    synced.server = h.server
    h.session = synced
  }
  h
}

## Attach the host-memory guard so hub steps drive the scheduler's over_limit input.
export proc hub_guard(hub: Hub, state: memory.State) -> Hub {
  var h = hub
  h.guard = state
  h
}

## Append received bytes to a connection, creating it on first use.
export proc hub_feed(hub: Hub, id: Str, data: Bytes) -> Hub {
  var h = hub
  var found = false
  var conns: List[Conn] = []
  for conn in h.conns {
    if conn.id == id {
      found = true
      var c = conn
      c.inbuf = bytes.concat([c.inbuf, data])
      conns += [c]
    } else {
      conns += [conn]
    }
  }
  if !found {
    var c = conn_new(id)
    c.inbuf = data
    conns += [c]
  }
  h.conns = conns
  h
}

## Mark a connection's peer gone; an active chat request is cancelled.
export proc hub_disconnect(hub: Hub, id: Str) -> Hub {
  var h = hub
  var conns: List[Conn] = []
  for conn in h.conns {
    if conn.id == id {
      var c = conn
      c.peer_closed = true
      if let active = c.active {
        h.server = server.cancel(h.server, active)
        h = hub_session_sync(h)
        if let session = h.session {
          var dropped = prefix_cache.session_cancel(session, active)
          dropped.server = h.server
          h.session = dropped
        }
        c.active = null
        c.closed = true
      } else if c.inbuf.len() == 0 {
        c.closed = true
      }
      conns += [c]
    } else {
      conns += [conn]
    }
  }
  h.conns = conns
  h
}

## True once at least one connection exists and every connection closed.
export proc hub_done(hub: Hub) -> Bool {
  if hub.conns.len() == 0 {
    return false
  }
  for conn in hub.conns {
    if !conn.closed {
      return false
    }
  }
  true
}

## Advance every connection, tick the server once and frame new output.
export proc hub_step(hub: Hub) -> Result[Step, Error] {
  var h = hub
  var conns: List[Conn] = []
  for conn in h.conns {
    if conn.closed or conn.active != null {
      conns += [conn]
    } else {
      let work = pump_conn(h, conn)?
      h = work.hub
      conns += [work.conn]
    }
  }
  h.conns = conns

  if let session = h.session {
    var next_session = session
    if let g = h.guard {
      let guarded = prefix_cache.session_tick_guarded(session, h.server.cfg, g, null,
                                                      h.server.device)?
      next_session = guarded.session
      h.guard = guarded.guard
    } else {
      next_session = prefix_cache.session_tick(session, h.server.cfg, false, false,
                                               h.server.device)?
    }
    h.session = next_session
    h.server = next_session.server
  } else {
    let prior_server = h.server
    var ticked = h.server
    if let g = h.guard {
      let guarded = server.tick_guarded(h.server, g, false, null)?
      ticked = guarded.server
      h.guard = guarded.guard
    } else {
      ticked = server.tick(h.server, false, false)?
    }
    h.server = ticked
    server.retire_replaced(prior_server, h.server)?
  }
  let taken = server.take_events(h.server)
  h.server = taken.server
  h = hub_session_sync(h)
  var delivered = h.conns
  for event in taken.events {
    delivered = deliver_event(delivered, event)
  }
  h.conns = delivered

  var pumped: List[Conn] = []
  for conn in h.conns {
    if !conn.closed and conn.active == null and conn.inbuf.len() > 0 {
      let work = pump_conn(h, conn)?
      h = work.hub
      pumped += [work.conn]
    } else {
      pumped += [conn]
    }
  }
  h.conns = pumped

  var emits: List[Emit] = []
  var finished: List[Conn] = []
  for conn in h.conns {
    var c = conn
    if c.outbuf.len() > 0 or (c.closed and !c.reported) {
      emits += [Emit(id: c.id, data: c.outbuf, closed: c.closed)]
      c.outbuf = b""
      if c.closed {
        c.reported = true
      }
    }
    finished += [c]
  }
  h.conns = finished
  Ok(Step(hub: h, emits: emits))
}

proc hub_busy(hub: Hub) -> Bool {
  for conn in hub.conns {
    if conn.active != null {
      return true
    }
  }
  false
}

## Serve the hub over an owned listener until max_chats complete or max_steps run.
export proc serve_listener(srv: server.Server, listener: TcpListener, max_chats: Int,
                           max_steps: Int) -> Result[ServeReport, Error] {
  serve_loop(srv, listener, max_chats, max_steps, null, null)
}

## Serve with the host-memory guard attached: hub ticks sample host memory every
## sample_every ticks and pass over_limit to the admission scheduler.
export proc serve_listener_guarded(srv: server.Server, listener: TcpListener, max_chats: Int,
                                   max_steps: Int, gate: memory.State) -> Result[ServeReport, Error] {
  serve_loop(srv, listener, max_chats, max_steps, gate, null)
}

## Serve with the host-memory guard and the persistent prefix cache attached.
export proc serve_listener_guarded_cached(srv: server.Server, store: prefix_cache.Store,
                                          listener: TcpListener, max_chats: Int, max_steps: Int,
                                          gate: memory.State) -> Result[ServeReport, Error] {
  serve_loop(srv, listener, max_chats, max_steps, gate, store)
}

proc serve_loop(srv: server.Server, listener: TcpListener, max_chats: Int, max_steps: Int,
                gate: memory.State?, store: prefix_cache.Store?) -> Result[ServeReport, Error] {
  let bound = listener.port
  var hub = hub_new(srv)
  if let s = store {
    hub = hub_cached(hub, s)
  }
  if let g = gate {
    hub = hub_guard(hub, g)
  }
  var live: List[Live] = []
  var next_conn = 0
  var steps = 0
  var chats = 0
  let base_completed = hub.server.completed
  var stop = false

  while !stop and steps < max_steps {
    var accepting = true
    while accepting {
      match listener.accept(timeout: 0ms) {
        Ok(sock) => {
          let id = f"c{next_conn}"
          next_conn += 1
          live += [Live(id: id, sock: sock)]
          hub = hub_feed(hub, id, b"")
        },
        Err(NetError.Timeout {message}) => {
          accepting = false
        },
        Err(e) => {
          for entry in live {
            match entry.sock.close() {
              Ok(_) => (),
              Err(_) => (),
            }
          }
          match listener.close() {
            Ok(_) => (),
            Err(_) => (),
          }
          return Err(error.failure("accept: " + e.message))
        },
      }
    }

    var polled: List[Live] = []
    for entry in live {
      match entry.sock.recv(65536, timeout: 0ms) {
        Ok(data) => {
          if data.len() == 0 {
            hub = hub_disconnect(hub, entry.id)
          } else {
            hub = hub_feed(hub, entry.id, data)
          }
          polled += [entry]
        },
        Err(NetError.Timeout {message}) => {
          polled += [entry]
        },
        Err(_) => {
          hub = hub_disconnect(hub, entry.id)
          polled += [entry]
        },
      }
    }
    live = polled

    let stepped = hub_step(hub)?
    hub = stepped.hub
    steps += 1

    var next_live: List[Live] = []
    for entry in live {
      var drop = false
      for emit in stepped.emits {
        if emit.id == entry.id {
          if emit.data.len() > 0 {
            match entry.sock.send(emit.data, timeout: 5s) {
              Ok(_) => (),
              Err(_) => {
                drop = true
              },
            }
          }
          if emit.closed {
            drop = true
          }
        }
      }
      if drop or !conn_matches(hub.conns, entry.id) {
        match entry.sock.close() {
          Ok(_) => (),
          Err(_) => (),
        }
        hub = hub_disconnect(hub, entry.id)
      } else {
        next_live += [entry]
      }
    }
    live = next_live

    chats = hub.server.completed - base_completed
    if max_chats > 0 and chats >= max_chats {
      stop = true
    }

    if !stop and steps < max_steps and !hub_busy(hub) {
      var reads: List[TcpConnection] = []
      for entry in live {
        reads += [entry.sock]
      }
      match net.wait_ready(readable: reads, listeners: [listener], timeout: 10ms) {
        Ok(_) => (),
        Err(_) => (),
      }
    }
  }

  for entry in live {
    match entry.sock.close() {
      Ok(_) => (),
      Err(_) => (),
    }
  }
  match listener.close() {
    Ok(_) => (),
    Err(_) => (),
  }
  var guard_samples = 0
  var guard_limited = 0
  if let g = hub.guard {
    guard_samples = g.samples
    guard_limited = g.limited_ticks
  }
  Ok(ServeReport(port: bound, chats: chats, steps: steps, guard_samples: guard_samples,
                 guard_limited: guard_limited))
}

## Listen on host:port and serve until max_chats complete or max_steps run.
export proc serve(srv: server.Server, host: Str, port: Int, max_chats: Int,
                  max_steps: Int) -> Result[ServeReport, Error] {
  let listener = net.listen(host, port)?
  serve_listener(srv, listener, max_chats, max_steps)
}
