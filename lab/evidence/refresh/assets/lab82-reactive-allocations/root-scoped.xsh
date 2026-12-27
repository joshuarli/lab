##! Owned deterministic logical fleet view; no web, browser or actual consumer execution.
type Host = {id: Str, name: Str, status: Str, parent: Str?, cpu: Int?}
type Event = {kind: Str, text: Str, n: Int, hosts: List[Host]}
type Input = {events: List[Event]}
type State = {hosts: List[Host], search: Str, chosen: List[Str], sort: Str, page: Int, opened: List[Str], epoch: Int, pending: Bool, message: Str?}
type Transition = {state: State, status: Str, effects: List[Str]}
type Placement = {roots: List[Str], guests: Map[List[Str]], away: List[Str]}
type Item = {key: Str, kind: Str, host: Str, name: Str, status: Str, cpu: Int?, guests: Int, expanded: Bool, text: Str}
type Node = {key: Str, html: Str}
type Entry = {item: Item, node: Node}
type Counters = {filter: Int, placement: Int, sort: Int, page: Int, counts: Int, serialized: Int, index_items: Int, key_items: Int, view_items: Int}
type Cache = {fkey: Str, matching: List[Str], pkey: Str, placed: Placement, skey: Str, sorted: List[Str], pagekey: Str, pages: Int, current: Int, visible: List[Str], ckey: Str, counts: List[Int], entries: Map[Entry], nodes: List[Node], counters: Counters}
type Patch = {kind: Str, key: Str, from: Int, to: Int, html: Str}

error ModelError = Missing(message: Str)
const LABELS = ["online", "stale", "offline", "unknown", "no samples", "revoked"]
const PAGE_SIZE = 10

pure initial() -> State {
  State(hosts: [], search: "", chosen: [], sort: "name", page: 1, opened: [], epoch: 0, pending: false, message: null)
}

pure validated(hosts: List[Host]) -> Str? {
  var ids: List[Str] = []
  for h in hosts {
    if h.id in ids { return "duplicate-id" }
    ids += [h.id]
  }
  for h in hosts {
    let cpu = h.cpu
    if h.id == "" or "/" in h.id or h.name == "" or h.status not in LABELS { return "invalid-host" }
    if h.parent == h.id or (cpu != null and (cpu < 0 or cpu > 100)) { return "invalid-host" }
  }
  null
}

pure transition(old: State, e: Event, mode: Str) -> Transition {
  var s = old
  let kind = e.kind
  let text = e.text
  let n = e.n
  if kind == "begin" {
    if n <= old.epoch { return Transition(state: old, status: "rejected", effects: ["reject:epoch"]) }
    let effects = if old.pending { [f"cancel:{old.epoch}", f"request:{n}"] } else { [f"request:{n}"] }
    s.epoch = n
    s.pending = true
    s.message = null
    return Transition(state: s, status: "accepted", effects:)
  }
  if kind == "complete" or kind == "failure" {
    if mode != "epoch" and (!old.pending or n != old.epoch) {
      return Transition(state: old, status: "stale", effects: [f"stale:{n}"])
    }
    if kind == "failure" {
      s.pending = false
      s.message = text
      return Transition(state: s, status: "accepted", effects: [f"error:{n}"])
    }
    let fault = validated(e.hosts)
    if fault != null { return Transition(state: old, status: "rejected", effects: [f"reject:{fault}"]) }
    s.hosts = e.hosts
    s.pending = false
    s.message = null
    return Transition(state: s, status: "accepted", effects: [f"commit:{n}"])
  }
  match kind {
    "page" => {
      if n < 1 { return Transition(state: old, status: "rejected", effects: ["reject:page"]) }
      s.page = n
    }
    "search" => {
      s.search = text
      s.page = 1
    }
    "toggle" => {
      if text not in LABELS { return Transition(state: old, status: "rejected", effects: ["reject:status"]) }
      if text in old.chosen { s.chosen = [v for v in old.chosen if v != text] } else { s.chosen += [text] }
      s.page = 1
    }
    "sort" => {
      if text not in ["name", "cpu"] { return Transition(state: old, status: "rejected", effects: ["reject:sort"]) }
      s.sort = text
    }
    "open" => {
      if text in old.opened { s.opened = [v for v in old.opened if v != text] } else { s.opened += [text] }
    }
    else => return Transition(state: old, status: "rejected", effects: ["reject:event"])
  }
  Transition(state: s, status: "accepted", effects: [])
}

pure looked(index: Map[Host], id: Str) -> Result[Host] {
  let h = index.get(id) ?? null
  if h == null { return Err(ModelError.Missing(message: id)) }
  Ok(h)
}
pure filter_ids(s: State) -> List[Str] {
  let q = s.search.trim().lower()
  [h.id for h in s.hosts if (s.chosen.is_empty() or h.status in s.chosen) and (q == "" or q in h.name.lower() or q in h.id)]
}
pure place(rows: List[Host]) -> Placement {
  let online = [h.id for h in rows if h.status == "online"]
  var roots: List[Str] = []
  var away: List[Str] = []
  var guests: Map[List[Str]] = {}
  for h in rows {
    let parent = h.parent
    if h.status != "online" { away += [h.id] } else if parent != null and parent in online {
      let prior = guests.get(parent) ?? []
      guests[parent] = [@prior, h.id]
    } else { roots += [h.id] }
  }
  Placement(roots:, guests:, away:)
}
pure order(rows: List[Host], mode: Str) -> List[Str] {
  let by_name = rows |> sort-by .name |> collect()
  if mode == "name" { return [h.id for h in by_name] }
  let measured = [h for h in by_name if h.cpu != null] |> sort-by(desc: true) (.cpu ?? 0) |> collect()
  let shown = [h.id for h in measured]
  let unknown = [h.id for h in by_name if h.cpu == null]
  [@shown, @unknown]
}
pure counts_for(hosts: List[Host]) -> List[Int] {
  [[h for h in hosts if h.status == label].len() for label in LABELS]
}
pure small(a: Int, b: Int) -> Int { if a < b { a } else { b } }
pure big(a: Int, b: Int) -> Int { if a > b { a } else { b } }
pure stats_zero() -> Counters {
  Counters(filter: 0, placement: 0, sort: 0, page: 0, counts: 0, serialized: 0, index_items: 0, key_items: 0, view_items: 0)
}
pure empty() -> Cache {
  Cache(fkey: "", matching: [], pkey: "", placed: Placement(roots: [], guests: {}, away: []), skey: "", sorted: [], pagekey: "", pages: 1, current: 1, visible: [], ckey: "", counts: [], entries: {}, nodes: [], counters: stats_zero())
}
pure special(key: Str, text: Str) -> Item {
  Item(key:, kind: key, host: "", name: "", status: "", cpu: null, guests: 0, expanded: false, text:)
}
pure host_item(h: Host, key: Str, kind: Str, count: Int, expanded: Bool) -> Item {
  Item(key:, kind:, host: h.id, name: h.name, status: h.status, cpu: h.cpu, guests: count, expanded:, text: "")
}
pure escape(raw: Str, mode: Str) -> Str {
  let amp = if mode == "escape" { raw } else { raw.replace("&", with: "&amp;") }
  amp.replace("<", with: "&lt;").replace(">", with: "&gt;").replace("\"", with: "&quot;").replace("'", with: "&#x27;")
}
pure render(i: Item, mode: Str) -> Node {
  let key = i.key
  if i.kind == "summary" { return Node(key:, html: f"<p data-key=\"summary\">{escape(i.text, mode)}</p>") }
  if i.kind == "pending" { return Node(key:, html: "<p role=\"status\">Loading</p>") }
  if i.kind == "notice" { return Node(key:, html: f"<p role=\"alert\">{escape(i.text, mode)}</p>") }
  let cpu = i.cpu
  let metric = if cpu == null { "-" } else { f"{cpu}" }
  Node(key:, html: f"<article data-key=\"{escape(key, mode)}\" data-host=\"{escape(i.host, mode)}\" data-region=\"{i.kind}\" data-guests=\"{i.guests}\" data-open=\"{i.expanded}\"><span class=\"name\">{escape(i.name, mode)}</span><span class=\"status\">{i.status}</span><span class=\"cpu\">{metric}</span></article>")
}
pure view_items(s: State, c: Cache, index: Map[Host]) -> Result[List[Item]] {
  let numbers = [f"{n}" for n in c.counts].join(",")
  let selected = s.chosen.join(",")
  let summary = f"page {c.current}/{c.pages}; total {c.sorted.len()}; all {s.hosts.len()}; counts {numbers}; selected {selected}"
  var out = [special("summary", summary)]
  if s.pending { out += [special("pending", "")] }
  let message = s.message
  if message != null { out += [special("notice", message)] }
  for id in c.visible {
    let h = looked(index, id)?
    let guests = c.placed.guests.get(id) ?? []
    let opened = !guests.is_empty() and id in s.opened
    out += [host_item(h, f"root/{id}", "root", guests.len(), opened)]
    if opened {
      for gid in guests {
        let guest = looked(index, gid)?
        out += [host_item(guest, f"guest/{id}/{gid}", "guest", 0, false)]
      }
    }
  }
  let away = [looked(index, id)? for id in c.placed.away] |> sort-by .name |> collect()
  for h in away { out += [host_item(h, f"away/{h.id}", "away", 0, false)] }
  Ok(out)
}
pure derive(s: State, prior: Cache, mode: Str) -> Result[Cache] {
  var c = prior
  var st = stats_zero()
  var index: Map[Host] = {}
  for h in s.hosts { index[h.id] = h }
  st.index_items = s.hosts.len()
  let projection = [{id: h.id, name: h.name, status: h.status} for h in s.hosts]
  st.key_items += projection.len()
  let fkey = json.encode({search: s.search, chosen: s.chosen, hosts: projection})?
  if fkey != c.fkey {
    c.fkey = fkey
    c.matching = filter_ids(s)
    st.filter += 1
  }
  let matches = [looked(index, id)? for id in c.matching]
  let placement = [{id: h.id, status: h.status, parent: h.parent} for h in matches]
  st.key_items += placement.len()
  let pkey = json.encode(placement)?
  if pkey != c.pkey {
    c.pkey = pkey
    c.placed = place(matches)
    st.placement += 1
  }
  let roots = [looked(index, id)? for id in c.placed.roots]
  let use_cpu = s.sort == "cpu" and mode != "sort"
  let sorting = [{id: h.id, name: h.name, cpu: if use_cpu { h.cpu } else { null }} for h in roots]
  st.key_items += sorting.len()
  let skey = json.encode({sort: s.sort, roots: sorting})?
  if skey != c.skey {
    c.skey = skey
    c.sorted = order(roots, s.sort)
    st.sort += 1
  }
  st.key_items += c.sorted.len()
  let pagekey = json.encode({ids: c.sorted, requested: s.page})?
  if pagekey != c.pagekey {
    c.pagekey = pagekey
    c.pages = big(1, (c.sorted.len() + PAGE_SIZE - 1) / PAGE_SIZE)
    c.current = small(s.page, c.pages)
    let start = (c.current - 1) * PAGE_SIZE
    let end = small(start + PAGE_SIZE, c.sorted.len())
    c.visible = c.sorted[start..end]
    st.page += 1
  }
  let statuses = [h.status for h in s.hosts]
  st.key_items += statuses.len()
  let ckey = json.encode(statuses)?
  if ckey != c.ckey {
    c.ckey = ckey
    c.counts = counts_for(s.hosts)
    st.counts += 1
  }
  let items = view_items(s, c, index)?
  st.view_items = items.len()
  var entries: Map[Entry] = {}
  var nodes: List[Node] = []
  for i in items {
    let old = prior.entries.get(i.key) ?? null
    let node = if old != null and (mode == "row" or old.item == i) { old.node } else {
      st.serialized += 1
      render(i, mode)
    }
    entries[i.key] = Entry(item: i, node:)
    nodes += [node]
  }
  c.entries = entries
  c.nodes = nodes
  c.counters = st
  Ok(c)
}
pure index_of(nodes: List[Node], key: Str) -> Int {
  for i in range(nodes.len()) { if nodes[i].key == key { return i } }
  -1
}
pure dropped(nodes: List[Node], at: Int) -> List[Node] {
  let before = nodes[..at]
  let after = nodes[at + 1..]
  [@before, @after]
}
pure inserted(nodes: List[Node], at: Int, node: Node) -> List[Node] {
  let before = nodes[..at]
  let after = nodes[at..]
  [@before, node, @after]
}
pure diff_nodes(old: List[Node], wanted: List[Node], mode: Str) -> List[Patch] {
  var work = old
  var changes: List[Patch] = []
  var i = work.len() - 1
  while i >= 0 {
    if mode == "recreate" or index_of(wanted, work[i].key) == -1 {
      changes += [Patch(kind: "remove", key: work[i].key, from: i, to: -1, html: "")]
      work = dropped(work, i)
    }
    i -= 1
  }
  for at in range(wanted.len()) {
    let node = wanted[at]
    let found = index_of(work, node.key)
    if found == -1 {
      changes += [Patch(kind: "insert", key: node.key, from: -1, to: at, html: node.html)]
      work = inserted(work, at, node)
    } else {
      if found != at {
        let existing = work[found]
        work = dropped(work, found)
        work = inserted(work, at, existing)
        changes += [Patch(kind: "move", key: node.key, from: found, to: at, html: "")]
      }
      if work[at].html != node.html {
        work[at] = node
        changes += [Patch(kind: "update", key: node.key, from: at, to: at, html: node.html)]
      }
    }
  }
  changes
}


# Snapshot reconciliation is an explicit atomic event source, not a delta API.
type Signal = {id: Str, added: Bool, removed: Bool, name: Bool, status: Bool, parent: Bool, cpu: Bool}
type Delta = {index: Map[Host], order_changed: Bool, signals: List[Signal], reads: Int, old_reads: Int, writes: Int}
type Work = {snapshot_reads: Int, old_id_reads: Int, index_writes: Int, signals: Int, signal_reads: Int, key_items: Int, stage_items: Int, row_items: Int, serialized: Int, filter: Int, placement: Int, sort: Int, page: Int, counts: Int, body_rebuild: Int, root_membership_items: Int, root_probes: Int}
type Reactive = {data: Cache, index: Map[Host], entries: Map[Entry], positions: Map[Int], host_keys: Map[Str], body: List[Node], header: Map[Entry], root_members: Map[Bool], work: Work}
pure work_zero() -> Work {
  Work(snapshot_reads: 0, old_id_reads: 0, index_writes: 0, signals: 0, signal_reads: 0, key_items: 0, stage_items: 0, row_items: 0, serialized: 0, filter: 0, placement: 0, sort: 0, page: 0, counts: 0, body_rebuild: 0, root_membership_items: 0, root_probes: 0)
}
pure fresh() -> Reactive {
  Reactive(data: empty(), index: {}, entries: {}, positions: {}, host_keys: {}, body: [], header: {}, root_members: {}, work: work_zero())
}
pure reconcile(old: State, s: State, prior: Map[Host], committed: Bool, mode: Str) -> Delta {
  if !committed { return Delta(index: prior, order_changed: false, signals: [], reads: 0, old_reads: 0, writes: 0) }
  var index = prior
  var seen: Map[Bool] = {}
  var signals: List[Signal] = []
  var order_changed = old.hosts.len() != s.hosts.len()
  var writes = 0
  for i in range(s.hosts.len()) {
    let h = s.hosts[i]
    let id = h.id
    seen[id] = true
    if i >= old.hosts.len() or old.hosts[i].id != id { order_changed = true }
    let previous = prior.get(id) ?? null
    if previous == null {
      signals += [Signal(id:, added: true, removed: false, name: false, status: false, parent: false, cpu: false)]
      index[id] = h
      writes += 1
    } else if previous != h {
      signals += [Signal(id:, added: false, removed: false, name: previous.name != h.name, status: previous.status != h.status, parent: previous.parent != h.parent, cpu: previous.cpu != h.cpu)]
      index[id] = h
      writes += 1
    }
  }
  for h in old.hosts {
    if (seen.get(h.id) ?? null) == null {
      if mode == "delete" {
        order_changed = false
      } else {
        signals += [Signal(id: h.id, added: false, removed: true, name: false, status: false, parent: false, cpu: false)]
        index = index.remove(h.id)
        writes += 1
      }
    }
  }
  Delta(index:, order_changed: order_changed and mode != "order", signals:, reads: s.hosts.len(), old_reads: old.hosts.len(), writes:)
}
pure headers(s: State, c: Cache) -> List[Item] {
  let numbers = [f"{n}" for n in c.counts].join(",")
  let selected = s.chosen.join(",")
  let summary = f"page {c.current}/{c.pages}; total {c.sorted.len()}; all {s.hosts.len()}; counts {numbers}; selected {selected}"
  var out = [special("summary", summary)]
  if s.pending { out += [special("pending", "")] }
  let message = s.message
  if message != null { out += [special("notice", message)] }
  out
}
pure reactive(old: State, s: State, prior: Reactive, committed: Bool, mode: Str) -> Result[Reactive] {
  var r = prior
  var c = prior.data
  var w = work_zero()
  let delta = reconcile(old, s, prior.index, committed, mode)
  r.index = delta.index
  w.snapshot_reads = delta.reads
  w.old_id_reads = delta.old_reads
  w.index_writes = delta.writes
  w.signals = delta.signals.len()
  let init = c.counts.is_empty()
  var filtering = init or delta.order_changed or s.search != old.search or s.chosen != old.chosen
  var placing = false
  var sorting = s.sort != old.sort
  var counting = init
  var body_dirty = s.opened != old.opened
  for sig in delta.signals {
    w.signal_reads += 1
    if sig.added or sig.removed or sig.name or sig.status { filtering = true }
    if sig.added or sig.removed or sig.status { counting = true }
    if sig.parent { placing = true }
    if sig.name { sorting = true }
    if sig.cpu and s.sort == "cpu" {
      w.root_probes += 1
      if (prior.root_members.get(sig.id) ?? false) and mode != "sort" { sorting = true }
    }
  }
  if filtering {
    c.matching = filter_ids(s)
    w.filter += 1
    w.stage_items += s.hosts.len()
    placing = true
  }
  if placing {
    let matches = [looked(r.index, id)? for id in c.matching]
    c.placed = place(matches)
    var root_members: Map[Bool] = {}
    for id in c.placed.roots {
      root_members[id] = true
      w.root_membership_items += 1
    }
    r.root_members = root_members
    w.placement += 1
    w.stage_items += matches.len()
    sorting = true
    body_dirty = true
  }
  if sorting {
    let roots = [looked(r.index, id)? for id in c.placed.roots]
    c.sorted = order(roots, s.sort)
    w.sort += 1
    w.stage_items += roots.len()
  }
  if sorting or init or s.page != old.page {
    c.pages = big(1, (c.sorted.len() + PAGE_SIZE - 1) / PAGE_SIZE)
    c.current = small(s.page, c.pages)
    let start = (c.current - 1) * PAGE_SIZE
    let end = small(start + PAGE_SIZE, c.sorted.len())
    c.visible = c.sorted[start..end]
    w.page += 1
    w.stage_items += c.visible.len()
    body_dirty = true
  }
  if counting {
    c.counts = counts_for(s.hosts)
    w.counts += 1
    w.stage_items += s.hosts.len()
  }
  var entries = prior.entries
  var hosts = prior.host_keys
  var positions = prior.positions
  var body = prior.body
  if body_dirty {
    w.body_rebuild += 1
    entries = {}
    positions = {}
    hosts = {}
    body = []
    let items = view_items(s,c,r.index)?
    for i in items {
      if i.host != "" {
        w.row_items += 1
        let prior_entry = prior.entries.get(i.key) ?? null
        let node = if prior_entry != null and prior_entry.item == i { prior_entry.node } else {
          w.serialized += 1
          render(i, "normal")
        }
        positions[i.key] = body.len()
        hosts[i.host] = i.key
        entries[i.key] = Entry(item: i,node:)
        body += [node]
      }
    }
  } else {
    for sig in delta.signals {
      w.signal_reads += 1
      let key = hosts.get(sig.id) ?? null
      if key != null and mode != "row" {
        let previous = entries.get(key) ?? null
        let at = positions.get(key) ?? null
        if previous == null or at == null { return Err(ModelError.Missing(message: key)) }
        let h = looked(r.index, sig.id)?
        let item = host_item(h, key, previous.item.kind, previous.item.guests, previous.item.expanded)
        w.row_items += 1
        if item != previous.item {
          let node = render(item, "normal")
          w.serialized += 1
          entries[key] = Entry(item:,node:)
          body[at] = node
        }
      }
    }
  }
  var hdr: Map[Entry] = {}
  var head_nodes: List[Node] = []
  for i in headers(s,c) {
    w.row_items += 1
    let previous = prior.header.get(i.key) ?? null
    let node = if previous != null and previous.item == i { previous.node } else {
      w.serialized += 1
      render(i, "normal")
    }
    hdr[i.key] = Entry(item: i,node:)
    head_nodes += [node]
  }
  c.nodes = [@head_nodes, @body]
  r.data = c
  r.entries = entries
  r.host_keys = hosts
  r.positions = positions
  r.body = body
  r.header = hdr
  r.work = w
  Ok(r)
}

# Measurement driver only; original function text above byte-identical.
type Trace = {event: Int, status: Str, effects: List[Str], nodes: List[Node], patches: List[Patch]}
type Compact = {event: Int, status: Str, effects: List[Str], nodes: Int, patch_counts: List[Int]}
let policy = args[0]
let input = json.decode(p"input.json".read_text()?)?.require(Input)?
var state = initial()
var traces: List[Trace] = []
var compact: List[Compact] = []
var cache = fresh()

for i in range(input.events.len()) {
  let e = input.events[i]
  let action = transition(state, e, "normal")
  let committed = e.kind == "complete" and action.status == "accepted"
  let next = reactive(state, action.state, cache, committed, "normal")?
  let patches = diff_nodes(cache.data.nodes, next.data.nodes, "normal")
  let counts = [[p for p in patches if p.kind == kind].len() for kind in ["insert","remove","move","update"]]
  compact += [Compact(event: i, status: action.status, effects: action.effects, nodes: next.data.nodes.len(), patch_counts: counts)]
  if policy != "compact" {
    traces += [Trace(event: i, status: action.status, effects: action.effects, nodes: next.data.nodes, patches: patches)]
  }
  state = action.state
  cache = next
}
if policy == "verify" {
  for row in traces { print (json.encode(row)?) }
} else {
  let final = if policy == "compact" { cache.data.nodes } else { traces[traces.len()-1].nodes }
  print (json.encode({events: compact, final: final, retained: traces.len()})?)
}
