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


# Measurement driver only; original function text above byte-identical.
type Trace = {event: Int, status: Str, effects: List[Str], nodes: List[Node], patches: List[Patch]}
type Compact = {event: Int, status: Str, effects: List[Str], nodes: Int, patch_counts: List[Int]}
let policy = args[0]
let input = json.decode(p"input.json".read_text()?)?.require(Input)?
var state = initial()
var traces: List[Trace] = []
var compact: List[Compact] = []
var cache = empty()

for i in range(input.events.len()) {
  let e = input.events[i]
  let action = transition(state, e, "normal")
  let next = derive(action.state, cache, "normal")?
  let patches = diff_nodes(cache.nodes, next.nodes, "normal")
  let counts = [[p for p in patches if p.kind == kind].len() for kind in ["insert","remove","move","update"]]
  compact += [Compact(event: i, status: action.status, effects: action.effects, nodes: next.nodes.len(), patch_counts: counts)]
  if policy != "compact" {
    traces += [Trace(event: i, status: action.status, effects: action.effects, nodes: next.nodes, patches: patches)]
  }
  state = action.state
  cache = next
}
if policy == "verify" {
  for row in traces { print (json.encode(row)?) }
} else {
  let final = if policy == "compact" { cache.nodes } else { traces[traces.len()-1].nodes }
  print (json.encode({events: compact, final: final, retained: traces.len()})?)
}
