"""XINF-5 oracle: prefix cache, persistence, corruption recovery and stats.

Tooling only: never executed by the candidate. The Python block model is
written from the xinfer/policy CONTRACT.md; the command chains, reference
generation and document builders reuse the stage3/stage4 oracles.
"""

from __future__ import annotations

import json
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "xinfer" / "reference"))
sys.path.insert(0, str(ROOT / "xinfer" / "native"))
import glimmer as ref  # noqa: E402
import tokenizer as toklib  # noqa: E402
import stage3_oracle as s3  # noqa: E402
import stage4_oracle as s4  # noqa: E402

SEED4 = s4.SEED4
MODEL = "fx"
MINI_S = s4.MINI_S


def chain_hash(model: str, parent: str | None, tokens: list[int]) -> str:
    start = b"omlx-root" if parent is None else bytes.fromhex(parent)
    fields = [str(t) for t in tokens]
    data = model.encode() + start + ("(" + ", ".join(fields) + ")").encode()
    return sha256(data).hexdigest()


class Blocks:
    def __init__(self, block_size, max_blocks, initial_blocks, model):
        self.block_size = block_size
        self.max_blocks = max_blocks
        self.model = model
        self.pool = {0: {"refs": 1, "live": True, "hash": None, "touched": 0}}
        self.queue = []
        self.cached = {}
        self.clock = 0
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self._grow(min(max_blocks, initial_blocks) - 1)

    @staticmethod
    def start(block_size, max_blocks, initial_blocks, model):
        if block_size < 2 or max_blocks < 1 or initial_blocks < 1:
            return "config", None
        return "ok", Blocks(block_size, max_blocks, initial_blocks, model)

    def _grow(self, extra):
        total = len(self.pool)
        for i in range(extra):
            self.pool[total + i] = {"refs": 0, "live": False, "hash": None, "touched": 0}
            self.queue.append(total + i)

    def lookup(self, tokens):
        blocks, hashes = [], []
        parent = None
        offset = 0
        misses = self.misses
        while self.block_size <= len(tokens) - offset:
            end = offset + self.block_size
            h = chain_hash(self.model, parent, tokens[offset:end])
            ids = self.cached.get(h, [])
            if not ids:
                misses += 1
                break
            blocks.append(ids[0])
            hashes.append(h)
            parent = h
            offset = end
        self.hits += len(blocks)
        self.misses = misses
        return blocks, hashes, offset

    def allocate(self, count):
        if count < 0:
            return None
        need = count - len(self.queue)
        room = self.max_blocks - len(self.pool)
        if need > 0:
            self._grow(min(min(need, room) + 128, room))
        if count > len(self.queue):
            return None
        blocks = self.queue[:count]
        self.queue = self.queue[count:]
        for bid in blocks:
            row = self.pool[bid]
            h = row["hash"]
            if h is not None:
                self.cached[h] = [i for i in self.cached.get(h, []) if i != bid]
                if not self.cached[h]:
                    del self.cached[h]
                self.evictions += 1
            self.clock += 1
            self.pool[bid] = {"refs": 1, "live": True, "hash": None, "touched": self.clock}
        return blocks

    def publish(self, blocks, tokens, cached, full):
        if cached < 0 or full > len(blocks) or full > len(tokens) // self.block_size:
            return "range"
        for bid in blocks:
            if bid < 0 or bid >= len(self.pool):
                return "range"
        if cached >= full:
            return "ok"
        parent = self.pool[blocks[cached - 1]]["hash"] if cached > 0 else None
        for i in range(cached, full):
            bid = blocks[i]
            row = self.pool[bid]
            if row["hash"] is not None:
                parent = row["hash"]
                continue
            h = chain_hash(self.model, parent, tokens[i * self.block_size:(i + 1) * self.block_size])
            self.pool[bid] = {**row, "hash": h}
            self.cached.setdefault(h, []).append(bid)
            parent = h
        return "ok"

    def acquire(self, bid, h):
        row = self.pool.get(bid)
        if row is None or bid == 0 or not row["live"] or row["hash"] != h:
            return False
        self.clock += 1
        self.pool[bid] = {**row, "refs": row["refs"] + 1, "touched": self.clock}
        return True

    def _recycle(self, bid, row, refs):
        self.pool[bid] = {**row, "refs": refs, "live": False, "hash": None}
        if row["live"]:
            self.queue.append(bid)
        h = row["hash"]
        if h is not None:
            self.cached[h] = [i for i in self.cached.get(h, []) if i != bid]
            if not self.cached[h]:
                del self.cached[h]

    def free(self, bid):
        row = self.pool.get(bid)
        if row is None or bid == 0 or not row["live"]:
            return False
        refs = row["refs"] - 1
        if refs > 0:
            self.pool[bid] = {**row, "refs": refs}
            return False
        self._recycle(bid, row, refs)
        return True

    def release(self, blocks):
        released = 0
        for bid in blocks:
            row = self.pool.get(bid)
            if row is None:
                continue
            if bid != 0 and row["live"] and row["refs"] > 0:
                self.pool[bid] = {**row, "refs": row["refs"] - 1}
                released += 1
        return released

    def evict(self, bid):
        row = self.pool.get(bid)
        if row is None or bid == 0 or row["refs"] > 0:
            return False
        self._recycle(bid, row, row["refs"])
        self.evictions += 1
        return True

    def evictable(self, count):
        found = []
        for bid in self.queue:
            if len(found) >= count:
                return found
            if self.pool[bid]["refs"] == 0:
                found.append(bid)
        idle = [{"id": bid, "touched": row["touched"]}
                for bid, row in self.pool.items() if row["live"] and row["refs"] == 0]
        idle.sort(key=lambda r: r["touched"])
        for row in idle:
            if len(found) >= count:
                return found
            found.append(row["id"])
        return found

    def stats(self):
        total = len(self.pool)
        free = len(self.queue)
        return [self.hits, self.misses, self.evictions, total, total - free, free]


def blocks_rows_expected() -> list[dict]:
    rows = []
    _, state = Blocks.start(4, 8, 2, "fx")
    rows.append({"op": "start", "result": "ok", "detail": "", "stats": state.stats()})
    ids = state.allocate(3)
    rows.append({"op": "allocate3", "result": "ok", "detail": json.dumps(ids), "stats": state.stats()})
    tokens = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
    res = state.publish(ids, tokens, 0, 3)
    rows.append({"op": "publish", "result": res, "detail": "", "stats": state.stats()})
    blocks1, hashes1, tok1 = state.lookup([1, 2, 3, 4, 5, 6, 7, 8, 9])
    rows.append({"op": "lookup1", "result": "ok", "detail": json.dumps([tok1, len(blocks1), len(hashes1)]), "stats": state.stats()})
    blocks2, hashes2, tok2 = state.lookup([1, 2, 3, 4, 9, 9, 9, 9])
    rows.append({"op": "lookup2", "result": "ok", "detail": json.dumps([tok2, len(blocks2), len(hashes2)]), "stats": state.stats()})
    rows.append({"op": "acquire-wrong", "result": f"{state.acquire(ids[0], '00')}".lower(), "detail": "", "stats": state.stats()})
    rows.append({"op": "acquire-right", "result": f"{state.acquire(ids[0], hashes1[0])}".lower(), "detail": "", "stats": state.stats()})
    rows.append({"op": "free1", "result": f"{state.free(ids[0])}".lower(), "detail": "", "stats": state.stats()})
    rows.append({"op": "release", "result": f"{state.release(ids)}", "detail": "", "stats": state.stats()})
    candidates = state.evictable(5)
    rows.append({"op": "evictable", "result": "ok", "detail": json.dumps(candidates), "stats": state.stats()})
    rows.append({"op": "evict2", "result": f"{state.evict(ids[1])}".lower(), "detail": "", "stats": state.stats()})
    ids2 = state.allocate(2)
    rows.append({"op": "allocate2", "result": "ok", "detail": json.dumps(ids2), "stats": state.stats()})
    blocks3, hashes3, tok3 = state.lookup(tokens)
    rows.append({"op": "lookup3", "result": "ok", "detail": json.dumps([tok3, len(blocks3), len(hashes3)]), "stats": state.stats()})
    neg = state.allocate(-1)
    rows.append({"op": "allocate-neg", "result": "none", "detail": "", "stats": state.stats()})
    return rows


class PyPrefix:
    """Abstract persistent store: hashes, entries, sequence, stats and recovery."""

    def __init__(self, bs, max_persisted):
        self.bs = bs
        self.max_persisted = max_persisted
        self.entries = {}
        self.clock = 0
        self.cached = set()
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self.stored = 0
        self.restored = 0
        self.corrupt = 0
        self.invalidated = 0

    def stats(self):
        return {"hits": self.hits, "misses": self.misses, "evictions": self.evictions,
                "stored": self.stored, "restored": self.restored, "corrupt": self.corrupt,
                "invalidated": self.invalidated, "blocks": len(self.entries)}

    def lookup(self, tokens):
        found = []
        parent = None
        offset = 0
        total_full = len(tokens) // self.bs
        missed = False
        while self.bs <= len(tokens) - offset:
            end = offset + self.bs
            h = chain_hash(MODEL, parent, tokens[offset:end])
            if h not in self.entries or h not in self.cached:
                missed = True
                break
            found.append(h)
            parent = h
            offset = end
        self.hits += len(found)
        if len(found) < total_full:
            self.misses += 1
        for h in found:
            self.clock += 1
            if h in self.entries:
                self.entries[h]["seq"] = self.clock
        return found, offset

    def restore(self, hashes):
        self.restored += len(hashes)

    def commit(self, tokens, offset):
        total_full = len(tokens) // self.bs
        if total_full == 0 or total_full * self.bs > offset:
            return
        # the internal probe does not count a store-level miss
        parent = None
        cached = 0
        probe_offset = 0
        while self.bs <= len(tokens) - probe_offset:
            end = probe_offset + self.bs
            h = chain_hash(MODEL, parent, tokens[probe_offset:end])
            if h not in self.entries or h not in self.cached:
                break
            cached += 1
            parent = h
            probe_offset = end
        if cached >= total_full:
            return
        for block in range(cached, total_full):
            h = chain_hash(MODEL, parent, tokens[block * self.bs:(block + 1) * self.bs])
            self.clock += 1
            self.entries[h] = {"parent": parent, "seq": self.clock}
            self.cached.add(h)
            self.stored += 1
            parent = h
        self.enforce_bound()

    def enforce_bound(self):
        while len(self.entries) > self.max_persisted:
            oldest = min(self.entries, key=lambda h: self.entries[h]["seq"])
            del self.entries[oldest]
            self.cached.discard(oldest)
            self.evictions += 1

    def corrupt_and_recover(self, corrupt_hashes):
        for h in corrupt_hashes:
            if h in self.entries:
                del self.entries[h]
            self.cached.discard(h)
            self.corrupt += 1
        survivors = sorted(self.entries.items(), key=lambda item: item[1]["seq"])
        kept = {}
        for h, row in survivors:
            parent = row["parent"]
            if parent is not None and parent not in kept:
                self.corrupt += 1
                continue
            kept[h] = row
        self.entries = kept
        self.cached = set(kept)
        self.clock = max((row["seq"] for row in kept.values()), default=0)
        self.enforce_bound()

    def reopened(self):
        copy = PyPrefix(self.bs, self.max_persisted)
        copy.entries = {h: dict(row) for h, row in self.entries.items()}
        copy.cached = set(self.cached)
        copy.clock = self.clock
        return copy

    def invalidate(self):
        self.invalidated += 1
        self.entries = {}
        self.cached = set()
        self.clock = 0


def prepare(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    toklib.write_fixture(directory, "tok-full", toklib.full_fixture())
    ref.export(MINI_S, SEED4, directory)

    def body(content, max_tokens, stream=False):
        return json.dumps({"model": MODEL, "messages": [{"role": "user", "content": content}],
                           "stream": stream, "max_tokens": max_tokens, "temperature": 0.0})

    bodies = {
        "p1": body("ace", 2),
        "p2": body("note", 2),
        "b1": body("ace", 1),
        "b2": body("note", 1),
        "b3": body("score", 1),
        "c1": body("Hello.", 4),
        "r1": body("Hello.", 4),
        "mstream": body("Hello.", 4),
    }
    (directory / "bodies.json").write_text(json.dumps(bodies) + "\n")


def expected_gen(tok, body_text):
    status, req = s4.parse_chat_request(body_text)
    assert status == "ok", req
    pstatus, prompt = s4.request_prompt(tok, req)
    assert pstatus == "ok", prompt
    model = s3.ReferenceModel(MINI_S, seed=SEED4)
    result = s3.greedy_run(model, tok, prompt, req["max_tokens"], [tok.special["<|eot|>"], tok.special["<|end_of_text|>"]],
                           req["stop"], False, seed=req["seed"])
    return req, prompt, result


def wire_finish(reason):
    return "length" if reason == "max-tokens" else "stop"


def expected_document(tok, req, prompt, result, request_id):
    tokens = result["tokens"]
    reasoning, content = s4.split_text(result["text"])
    calls = s4.extract_tool_calls(tok.decode(tokens), request_id, req["tools"])
    finish = wire_finish(result["reason"])
    message = {"role": "assistant", "content": content,
               "reasoning_content": reasoning if reasoning else None,
               "tool_calls": calls if calls else None}
    usage = {"prompt_tokens": len(prompt), "completion_tokens": len(tokens),
             "total_tokens": len(prompt) + len(tokens)}
    doc = {"id": "chatcmpl-" + request_id, "object": "chat.completion", "model": MODEL,
           "choices": [{"index": 0, "message": message, "finish_reason": finish}], "usage": usage}
    return doc


class Report:
    def __init__(self):
        self.failures = {}
        self.checked = {}

    def check(self, group, key, actual, expected):
        self.checked[group] = self.checked.get(group, 0) + 1
        if actual != expected:
            print(f"FAIL {group} {key}: {actual!r} != {expected!r}")
            self.failures[group] = self.failures.get(group, 0) + 1

    def close(self, group, key, actual, expected, rel, absolute):
        self.checked[group] = self.checked.get(group, 0) + 1
        if not isinstance(actual, list) or len(actual) != len(expected):
            print(f"FAIL {group} {key}: length")
            self.failures[group] = self.failures.get(group, 0) + 1
            return
        for i, (a, e) in enumerate(zip(actual, expected)):
            tol = max(absolute, rel * abs(e))
            if not isinstance(a, (int, float)) or isinstance(a, bool) or abs(a - e) > tol:
                print(f"FAIL {group} {key}[{i}]: {a} != {e} (tol {tol})")
                self.failures[group] = self.failures.get(group, 0) + 1
                return


def stats_without_bytes(view):
    return {k: view[k] for k in ("hits", "misses", "evictions", "stored", "restored", "corrupt", "invalidated", "blocks")}


def check_consistency(rep, group, name, view, files=None):
    if files is not None:
        rep.check(group, f"{name}.files_eq_blocks", files["files"], view["blocks"])
    if files is not None:
        rep.check(group, f"{name}.bytes_eq_disk", files["bytes"], view["disk_bytes"])


def load_records(path):
    records = {}
    for line in path.read_text().splitlines():
        name, sep, raw = line.partition(" ")
        if sep:
            records[name] = json.loads(raw)
    return records


def check_cpu(records, directory):
    rep = Report()
    tok = s4.full_tok()
    cfg_text = (directory / "mini-s.json").read_text()
    quant_text = (directory / "mini-s.quant.json").read_text()
    bodies = json.loads((directory / "bodies.json").read_text())
    model_id = sha256(("fx\n" + cfg_text + "\n" + quant_text).encode()).hexdigest()
    other_id = sha256(("fx\n" + cfg_text + "\n" + '{"bits":5,"group_size":64,"mode":"affine"}').encode()).hexdigest()

    # blocks
    group = "5/synthetic/blocks"
    rep.check(group, "start_config", records.get("blocks.start_config"), "config")
    expected_rows = blocks_rows_expected()
    for row in expected_rows:
        try:
            row["detail"] = json.dumps(json.loads(row["detail"]), separators=(",", ":"))
        except Exception:
            pass
    rep.check(group, "rows", records.get("blocks.rows"), expected_rows)

    # prefix-stats
    group = "5/synthetic/prefix-stats"
    store = PyPrefix(6, 32)
    req, prompt, result = expected_gen(tok, bodies["p1"])
    rep.check(group, "first_submit_matched", records.get("prefix.first_submit_matched"), 0)
    store.lookup(prompt)
    rep.check(group, "a1.tokens", records.get("prefix.a1.tokens"), result["tokens"])
    rep.check(group, "a1.finish", records.get("prefix.a1.finish"), wire_finish(result["reason"]))
    store.commit(prompt + result["tokens"], len(prompt) + len(result["tokens"]))
    after = records.get("prefix.after_commit")
    rep.check(group, "after_commit.stats", stats_without_bytes(after), store.stats())
    check_consistency(rep, group, "after_commit", after, records.get("prefix.after_commit_files"))
    partial = prompt[:8]
    hashes_partial, matched_partial = store.lookup(partial)
    rep.check(group, "partial_matched", records.get("prefix.partial_matched"), matched_partial)
    hashes_hit, matched_hit = store.lookup(prompt)
    rep.check(group, "hit_matched", records.get("prefix.hit_matched"), matched_hit)
    rep.check(group, "hit_hashes_len", records.get("prefix.hit_hashes_len"), len(hashes_hit))
    store.restore(hashes_hit)
    rep.check(group, "restore_offset", records.get("prefix.restore_offset"), matched_hit)
    window = MINI_S.window
    rep.check(group, "restore_lengths", records.get("prefix.restore_lengths"), [min(matched_hit, window), matched_hit])
    req2, prompt2, _ = expected_gen(tok, bodies["p2"])
    store.lookup(prompt2)
    look_miss = records.get("prefix.miss_matched")
    rep.check(group, "miss_matched", look_miss, 0)
    rep.check(group, "after_lookups.stats", stats_without_bytes(records.get("prefix.after_lookups")), store.stats())
    # persist-restart
    group = "5/synthetic/persist-restart"
    store = PyPrefix(6, 32)
    req, prompt, result = expected_gen(tok, bodies["r1"])
    store.lookup(prompt)
    store.commit(prompt + result["tokens"], len(prompt) + len(result["tokens"]))
    rep.check(group, "before.tokens", records.get("restart.before.tokens"), result["tokens"])
    rep.check(group, "before.finish", records.get("restart.before.finish"), wire_finish(result["reason"]))
    rep.check(group, "before.stats", stats_without_bytes(records.get("restart.before.stats")), store.stats())
    check_consistency(rep, group, "before", records.get("restart.before.stats"), records.get("restart.before.files"))
    store = store.reopened()
    rep.check(group, "reopen.stats", stats_without_bytes(records.get("restart.reopen.stats")), store.stats())
    hashes, matched = store.lookup(prompt)
    rep.check(group, "submit.matched", records.get("restart.submit.matched"), matched)
    rep.check(group, "submit.offset", records.get("restart.submit.offset"), matched)
    rep.check(group, "submit.pending", records.get("restart.submit.pending"), len(prompt) - matched)
    store.restore(hashes)
    store.commit(prompt + result["tokens"], len(prompt) + len(result["tokens"]))
    rep.check(group, "after.tokens", records.get("restart.after.tokens"), result["tokens"])
    rep.check(group, "after.finish", records.get("restart.after.finish"), wire_finish(result["reason"]))
    rep.check(group, "after.stats", stats_without_bytes(records.get("restart.after.stats")), store.stats())
    doc_rows = read_last_logits_check(rep, group, records.get("restart.after.logits"), tok, prompt, result["tokens"])
    events = s4.norm_events(records.get("restart.after.events"))
    expected_doc = expected_document(tok, req, prompt, result, "r1")
    rep.check(group, "after.events", events, [["r1", False, True, ["json", expected_doc]]])
    if events and events[0][3][0] == "json":
        s4.validate_completion(events[0][3][1])

    # invalidation
    group = "5/synthetic/invalidation"
    rep.check(group, "differs", records.get("identity.differs"), True)
    rep.check(group, "invalidated.stats",
              {k: records.get("restart.invalidate.stats", {}).get(k) for k in ("invalidated", "blocks")},
              {"invalidated": 1, "blocks": 0})
    rep.check(group, "files_old", records.get("restart.invalidate.files_old"), {"files": 0, "bytes": 0})
    rep.check(group, "files_new_empty", records.get("restart.invalidate.files_new"), {"files": 0, "bytes": 0})
    fresh = PyPrefix(6, 32)
    fresh.lookup(prompt)
    rep.check(group, "submit_matched", records.get("invalidate.submit_matched"), 0)
    fresh.commit(prompt + result["tokens"], len(prompt) + len(result["tokens"]))
    rep.check(group, "tokens", records.get("invalidate.tokens"), result["tokens"])
    rep.check(group, "finish", records.get("invalidate.finish"), wire_finish(result["reason"]))
    inv_stats = records.get("invalidate.stats", {})
    fresh.invalidated = 1
    rep.check(group, "stats", stats_without_bytes(inv_stats), fresh.stats())
    check_consistency(rep, group, "invalidate", inv_stats, records.get("invalidate.files_new"))
    if inv_stats.get("invalidated") != 1 or inv_stats.get("restored") != 0:
        raise AssertionError("invalidation fixture did not stay invalidated")

    # corruption
    group = "5/synthetic/corruption"
    store = PyPrefix(3, 32)
    req, prompt, result = expected_gen(tok, bodies["c1"])
    store.lookup(prompt)
    store.commit(prompt + result["tokens"], len(prompt) + len(result["tokens"]))
    rep.check(group, "before.stats", stats_without_bytes(records.get("corrupt.before.stats")), store.stats())
    tokens_all = prompt + result["tokens"]
    total_blocks = len(tokens_all) // 3
    hashes = []
    parent = None
    for block in range(total_blocks):
        h = chain_hash(MODEL, parent, tokens_all[block * 3:(block + 1) * 3])
        hashes.append(h)
        parent = h
    rep.check(group, "block_count", records.get("corrupt.block_count"), total_blocks)
    if total_blocks < 6:
        raise AssertionError(f"corruption fixture needs 6 blocks, has {total_blocks}")
    corrupt_set = [hashes[1], hashes[3], hashes[4], hashes[5]]
    store.corrupt_and_recover(corrupt_set)
    corrupt_count = store.corrupt
    store = store.reopened()
    store.corrupt = corrupt_count
    after = records.get("corrupt.after.stats")
    rep.check(group, "after.stats", stats_without_bytes(after), store.stats())
    check_consistency(rep, group, "after", after, records.get("corrupt.after.files"))
    hashes_after, matched_after = store.lookup(prompt)
    rep.check(group, "after.matched", records.get("corrupt.after.matched"), matched_after)
    if records.get("corrupt.rename.unused") != [64, 64]:
        raise AssertionError("hash names are not 64 hex chars")
    if stats_without_bytes(after)["corrupt"] < len(corrupt_set):
        raise AssertionError("corruption count too low")

    # bounded
    group = "5/synthetic/bounded"
    store = PyPrefix(6, 5)
    reqs = {}
    for name in ("b1", "b2", "b3"):
        reqs[name] = expected_gen(tok, bodies[name])
    for name in ("b1", "b2"):
        req, prompt, result = reqs[name]
        store.lookup(prompt)
        store.commit(prompt + result["tokens"], len(prompt) + len(result["tokens"]))
        if name == "b1":
            rep.check(group, "after_a.stats", stats_without_bytes(records.get("bounded.after_a")), store.stats())
        if name == "b2":
            rep.check(group, "after_b.stats", stats_without_bytes(records.get("bounded.after_b")), store.stats())
    req, prompt, result = reqs["b1"]
    store.lookup(prompt)
    rep.check(group, "touch_a_matched", records.get("bounded.touch_a_matched"), (len(prompt) // 6) * 6)
    req, prompt, result = reqs["b3"]
    store.lookup(prompt)
    store.commit(prompt + result["tokens"], len(prompt) + len(result["tokens"]))
    after_c = records.get("bounded.after_c")
    rep.check(group, "after_c.stats", stats_without_bytes(after_c), store.stats())
    check_consistency(rep, group, "after_c", after_c, records.get("bounded.after_c_files"))
    if after_c["blocks"] > 5 or after_c["evictions"] < 1:
        raise AssertionError("bounded fixture did not evict above max_persisted")
    req, prompt, result = reqs["b2"]
    hashes_b, matched_b = store.lookup(prompt)
    rep.check(group, "lookup_b", records.get("bounded.lookup_b"), matched_b)
    rep.check(group, "lookup_b_stats", stats_without_bytes(records.get("bounded.lookup_b_stats")), store.stats())
    req, prompt, result = reqs["b1"]
    hashes_a, matched_a = store.lookup(prompt)
    rep.check(group, "lookup_a", records.get("bounded.lookup_a"), matched_a)
    rep.check(group, "lookup_a_stats", stats_without_bytes(records.get("bounded.lookup_a_stats")), store.stats())
    if matched_b != 0 or matched_a <= 0:
        raise AssertionError(f"bounded expectation shape changed: a={matched_a} b={matched_b}")

    return finish(rep, ["5/synthetic/blocks", "5/synthetic/prefix-stats", "5/synthetic/persist-restart",
                        "5/synthetic/invalidation", "5/synthetic/corruption", "5/synthetic/bounded"])


def read_last_logits_check(rep, group, actual, tok, prompt, tokens):
    model = s3.ReferenceModel(MINI_S, seed=SEED4)
    cache = model.cache()
    row = None
    for token in prompt + tokens:
        row = model.step(token, cache)
    rep.close(group, "final_logits", actual, row, 2e-5, 2e-5)
    return row


def check_gpu(records, directory):
    rep = Report()
    group = "5/metal/server-restart"
    tok = s4.full_tok()
    bodies = json.loads((directory / "bodies.json").read_text())
    req, prompt, result = expected_gen(tok, bodies["mstream"])
    rep.check(group, "before.tokens", records.get("metal.before.tokens"), result["tokens"])
    rep.check(group, "before.finish", records.get("metal.before.finish"), wire_finish(result["reason"]))
    reopen = records.get("metal.reopen.stats", {})
    if reopen.get("blocks", 0) < 1 or reopen.get("corrupt", 1) != 0:
        raise AssertionError(f"metal reopen stats wrong: {reopen}")
    expected_matched = (len(prompt) // 6) * 6
    rep.check(group, "submit.matched", records.get("metal.submit.matched"), expected_matched)
    rep.check(group, "submit.offset", records.get("metal.submit.offset"), expected_matched)
    rep.check(group, "submit.pending", records.get("metal.submit.pending"), len(prompt) - expected_matched)
    tokens = records.get("metal.after.tokens")
    finish = records.get("metal.after.finish")
    rows = records.get("metal.after.step_logits")
    prompt_len = records.get("metal.after.prompt_len")
    rep.check(group, "prompt_len", prompt_len, len(prompt))
    if not isinstance(rows, list) or len(rows) != len(tokens) + 1:
        rep.check(group, "row_count", len(rows) if isinstance(rows, list) else rows, len(tokens) + 1)
        return finish_report(rep, group)
    model = s3.ReferenceModel(MINI_S, seed=SEED4)
    cache = model.cache()
    row = None
    for token in prompt:
        row = model.step(token, cache)
    ref_rows = [row]
    for token in tokens:
        ref_rows.append(model.step(token, cache))
    for i in range(len(tokens) + 1):
        rep.close(group, f"row.{i}", rows[i], ref_rows[i], 2e-2, 5e-2)
    picks = []
    for i in range(len(tokens)):
        top = sorted(range(len(rows[i])), key=lambda k: (-rows[i][k], k))[0]
        picks.append(top)
    rep.check(group, "sample.tokens", tokens, picks)
    rep.check(group, "finish", finish, "length")
    after = records.get("metal.after.stats", {})
    if after.get("restored", 0) < 1:
        raise AssertionError("metal restart did not restore blocks")
    return finish_report(rep, group)


def finish_report(rep, *groups):
    failed = 0
    for group in groups:
        if rep.failures.get(group, 0):
            print(f"{group} FAILED ({rep.failures[group]} checks)")
            failed += 1
        else:
            print(f"{group} passed")
    if failed:
        print("oracle: FAILURES")
        return 1
    print("oracle: all groups passed")
    return 0


def finish(rep, groups):
    return finish_report(rep, *groups)


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "prepare":
        prepare(Path(sys.argv[2]))
        return 0
    if len(sys.argv) == 4 and sys.argv[1] == "check":
        records = load_records(Path(sys.argv[2]))
        dev = sys.argv[3]
        if dev == "cpu":
            return check_cpu(records, Path(sys.argv[2]).parent)
        return check_gpu(records, Path(sys.argv[2]).parent)
    print("usage: stage5_oracle.py prepare DIR | check ACTUAL cpu|gpu", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
