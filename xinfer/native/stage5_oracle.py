"""XINF-5 oracle: prefix cache, persistence, corruption recovery and stats.

Tooling only: never executed by the candidate. The Python block model is
written from the xinfer/policy CONTRACT.md; the command chains, reference
generation and document builders reuse the stage3/stage4 oracles.
"""

from __future__ import annotations

import json
import struct
import sys
from dataclasses import replace
from enum import Enum
from hashlib import sha256
from pathlib import Path
from typing import TypedDict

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


BLOCK_MAGIC = b"XINFBLK\x00"
BLOCK_VERSION = 2
FIXED_HEADER_BYTES = 125
LAYER_DESC_BYTES = 31
CHECKSUM_BYTES = 64
DTYPE_CODES = {"f32": 0, "bf16": 1}
DTYPE_ITEMSIZE = {"f32": 4, "bf16": 2}


class BlockErrorCode(Enum):
    HEADER = "header"
    CHECKSUM = "checksum"
    TOKENS = "tokens"
    LAYER = "layer"
    OVERSIZED = "oversized"
    CACHE_SHAPE = "cache-shape"


class BlockFormatError(ValueError):
    def __init__(self, code: BlockErrorCode) -> None:
        super().__init__(code.value)
        self.code = code


class LayerRecord(TypedDict):
    index: int
    positions: int
    keys: bytes
    values: bytes


class BlockRecord(TypedDict):
    version: int
    hash: str
    parent: str | None
    model_id: str
    tokens: list[int]
    full: list[LayerRecord]
    tail: list[LayerRecord]
    seq: int


POOL_FIELDS = ("hits", "misses", "evictions", "total", "allocated", "free")


class PoolRecord(TypedDict):
    hits: int
    misses: int
    evictions: int
    total: int
    allocated: int
    free: int


def decode_pool(raw: object) -> PoolRecord | None:
    if not isinstance(raw, dict):
        return None
    if any(name not in raw or not isinstance(raw[name], int) or isinstance(raw[name], bool)
           for name in POOL_FIELDS):
        return None
    return {"hits": raw["hits"], "misses": raw["misses"], "evictions": raw["evictions"],
            "total": raw["total"], "allocated": raw["allocated"], "free": raw["free"]}


def valid_digest(text: str) -> bool:
    return len(text) == 64 and all(c in "0123456789abcdef" for c in text)


def max_block_bytes(cfg: ref.Config, block_size: int) -> int:
    """Conservative upper bound: 4-byte elements and a full sliding window per tail layer."""
    width = cfg.kv_heads * cfg.head_dim
    positions = sum(block_size if t == "full" else cfg.window for t in cfg.layers)
    header = FIXED_HEADER_BYTES + block_size * 4 + len(cfg.layers) * LAYER_DESC_BYTES
    return header + positions * width * 8 + CHECKSUM_BYTES


def block_file_bytes(cfg: ref.Config, block_size: int, dtype: str, tail_positions: int) -> int:
    """Exact v2 block size: native-dtype payloads of each block's own positions."""
    width = cfg.kv_heads * cfg.head_dim
    itemsize = DTYPE_ITEMSIZE[dtype]
    positions = sum(block_size if t == "full" else tail_positions for t in cfg.layers)
    header = FIXED_HEADER_BYTES + block_size * 4 + len(cfg.layers) * LAYER_DESC_BYTES
    return header + positions * width * 2 * itemsize + CHECKSUM_BYTES


def encode_block(cfg: ref.Config, payload: BlockRecord, dtype: str = "f32") -> bytes:
    """Independent writer for the XINF-6 version 2 binary block format."""
    code = DTYPE_CODES[dtype]
    itemsize = DTYPE_ITEMSIZE[dtype]
    tokens = payload["tokens"]
    full = payload["full"]
    tail = payload["tail"]
    if len(full) + len(tail) != len(cfg.layers):
        raise BlockFormatError(BlockErrorCode.CACHE_SHAPE)
    if payload["version"] != BLOCK_VERSION:
        raise BlockFormatError(BlockErrorCode.HEADER)
    if payload["seq"] < 0 or payload["seq"] >= 1 << 63:
        raise BlockFormatError(BlockErrorCode.HEADER)
    if any(token < 0 or token >= 1 << 32 for token in tokens):
        raise BlockFormatError(BlockErrorCode.TOKENS)
    if not valid_digest(payload["model_id"]) or not valid_digest(payload["hash"]):
        raise BlockFormatError(BlockErrorCode.HEADER)
    parent = payload["parent"]
    if parent is not None and not valid_digest(parent):
        raise BlockFormatError(BlockErrorCode.HEADER)
    body = bytearray(BLOCK_MAGIC)
    body += struct.pack("<III", BLOCK_VERSION, len(tokens), len(full) + len(tail))
    body += bytes.fromhex(payload["model_id"])
    body += bytes.fromhex(payload["hash"])
    if parent is None:
        body += b"\x00" + bytes(32)
    else:
        body += b"\x01" + bytes.fromhex(parent)
    body += struct.pack("<Q", payload["seq"])
    for token in tokens:
        body += struct.pack("<I", token)
    data_parts = []
    for layers, kind in ((full, 0), (tail, 1)):
        for layer in layers:
            index = layer["index"]
            if index < 0 or index >= len(cfg.layers):
                raise BlockFormatError(BlockErrorCode.LAYER)
            expected = 0 if cfg.layers[index] == "full" else 1
            if expected != kind:
                raise BlockFormatError(BlockErrorCode.LAYER)
            positions = layer["positions"]
            if kind == 0 and positions != len(tokens):
                raise BlockFormatError(BlockErrorCode.LAYER)
            if kind == 1 and (positions < 1 or positions > len(tokens) or positions > cfg.window):
                raise BlockFormatError(BlockErrorCode.LAYER)
            width = cfg.kv_heads * cfg.head_dim
            expected = positions * width * itemsize
            if len(layer["keys"]) != expected or len(layer["values"]) != expected:
                raise BlockFormatError(BlockErrorCode.LAYER)
            body += struct.pack("<I", index)
            body += bytes([kind, code])
            body += struct.pack("<III", positions, cfg.kv_heads, cfg.head_dim)
            body += bytes([code])
            body += struct.pack("<III", positions, cfg.kv_heads, cfg.head_dim)
            data_parts.extend([layer["keys"], layer["values"]])
    body += b"".join(data_parts)
    return bytes(body) + sha256(bytes(body)).hexdigest().encode()


def decode_block(cfg: ref.Config, data: bytes, expected_hash: str, model_id: str,
                 block_size: int, dtype: str = "f32") -> BlockRecord:
    """Independent reader and validator for the XINF-6 version 2 binary block format."""
    code = DTYPE_CODES[dtype]
    itemsize = DTYPE_ITEMSIZE[dtype]
    size = len(data)
    if size > max_block_bytes(cfg, block_size):
        raise BlockFormatError(BlockErrorCode.OVERSIZED)
    if size < FIXED_HEADER_BYTES + CHECKSUM_BYTES:
        raise BlockFormatError(BlockErrorCode.HEADER)
    checksum_text = data[-CHECKSUM_BYTES:].decode("ascii", "replace")
    if len(checksum_text) != 64 or any(c not in "0123456789abcdef" for c in checksum_text):
        raise BlockFormatError(BlockErrorCode.CHECKSUM)
    if sha256(data[:-CHECKSUM_BYTES]).hexdigest() != checksum_text:
        raise BlockFormatError(BlockErrorCode.CHECKSUM)
    if data[:8] != BLOCK_MAGIC:
        raise BlockFormatError(BlockErrorCode.HEADER)
    version, token_count, layer_count = struct.unpack_from("<III", data, 8)
    if version != BLOCK_VERSION:
        raise BlockFormatError(BlockErrorCode.HEADER)
    if token_count != block_size:
        raise BlockFormatError(BlockErrorCode.TOKENS)
    if layer_count != len(cfg.layers):
        raise BlockFormatError(BlockErrorCode.LAYER)
    if not valid_digest(model_id) or not valid_digest(expected_hash):
        raise BlockFormatError(BlockErrorCode.HEADER)
    if data[20:52] != bytes.fromhex(model_id):
        raise BlockFormatError(BlockErrorCode.HEADER)
    if data[52:84] != bytes.fromhex(expected_hash):
        raise BlockFormatError(BlockErrorCode.HEADER)
    parent_flag = data[84]
    if parent_flag == 0:
        if data[85:117] != bytes(32):
            raise BlockFormatError(BlockErrorCode.HEADER)
        parent = None
    elif parent_flag == 1:
        parent = data[85:117].hex()
    else:
        raise BlockFormatError(BlockErrorCode.HEADER)
    seq = struct.unpack_from("<Q", data, 117)[0]
    if seq >= 1 << 63:
        raise BlockFormatError(BlockErrorCode.HEADER)
    tokens_offset = FIXED_HEADER_BYTES
    desc_offset = tokens_offset + token_count * 4
    payload_offset = desc_offset + layer_count * LAYER_DESC_BYTES
    checksum_offset = size - CHECKSUM_BYTES
    if desc_offset > checksum_offset or payload_offset > checksum_offset:
        raise BlockFormatError(BlockErrorCode.LAYER)
    tokens = [struct.unpack_from("<I", data, tokens_offset + 4 * i)[0] for i in range(token_count)]
    descs = []
    seen_indices = set()
    for i in range(layer_count):
        offset = desc_offset + i * LAYER_DESC_BYTES
        index = struct.unpack_from("<I", data, offset)[0]
        kind = data[offset + 4]
        key_dtype = data[offset + 5]
        key_length, key_heads, key_dim = struct.unpack_from("<III", data, offset + 6)
        value_dtype = data[offset + 18]
        value_length, value_heads, value_dim = struct.unpack_from("<III", data, offset + 19)
        if index >= len(cfg.layers) or index in seen_indices:
            raise BlockFormatError(BlockErrorCode.LAYER)
        seen_indices.add(index)
        expected_kind = 0 if cfg.layers[index] == "full" else 1
        if kind not in (0, 1) or kind != expected_kind or key_dtype != value_dtype or key_dtype != code:
            raise BlockFormatError(BlockErrorCode.LAYER)
        if key_heads != cfg.kv_heads or value_heads != cfg.kv_heads:
            raise BlockFormatError(BlockErrorCode.LAYER)
        if key_dim != cfg.head_dim or value_dim != cfg.head_dim:
            raise BlockFormatError(BlockErrorCode.LAYER)
        if key_length < 1 or key_length != value_length:
            raise BlockFormatError(BlockErrorCode.LAYER)
        if kind == 0 and key_length != block_size:
            raise BlockFormatError(BlockErrorCode.LAYER)
        if kind == 1 and (key_length > block_size or key_length > cfg.window):
            raise BlockFormatError(BlockErrorCode.LAYER)
        descs.append((index, kind, key_length, key_heads, key_dim))
    cursor = payload_offset
    full: list[LayerRecord] = []
    tail: list[LayerRecord] = []
    for index, kind, positions, heads, dim in descs:
        byte_len = positions * heads * dim * itemsize
        if cursor + 2 * byte_len > checksum_offset:
            raise BlockFormatError(BlockErrorCode.LAYER)
        keys = data[cursor:cursor + byte_len]
        values = data[cursor + byte_len:cursor + 2 * byte_len]
        cursor += 2 * byte_len
        layer: LayerRecord = {"index": index, "positions": positions, "keys": keys, "values": values}
        (full if kind == 0 else tail).append(layer)
    if cursor != checksum_offset:
        raise BlockFormatError(BlockErrorCode.LAYER)
    return {"version": BLOCK_VERSION, "hash": expected_hash, "parent": parent,
            "model_id": model_id, "tokens": tokens, "full": full, "tail": tail, "seq": seq}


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
    return rows, hashes1, hashes2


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

    def recover(self, bad_hashes, extra_bad=0, capacity=None):
        reopened = PyPrefix(self.bs, self.max_persisted)
        corrupt = extra_bad
        kept = {}
        for h in sorted(self.entries, key=lambda item: self.entries[item]["seq"]):
            row = self.entries[h]
            if h in bad_hashes:
                corrupt += 1
                continue
            if row["parent"] is not None and row["parent"] not in kept:
                corrupt += 1
                continue
            if capacity is not None and len(kept) >= capacity:
                corrupt += 1
                continue
            kept[h] = dict(row)
            reopened.clock = max(reopened.clock, row["seq"])
        reopened.entries = kept
        reopened.cached = set(kept)
        reopened.corrupt = corrupt
        reopened.enforce_bound()
        return reopened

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

    def read_block_file(self, path: Path | str, cfg: ref.Config, expected_hash: str,
                        model_id: str) -> BlockRecord:
        data = Path(path).read_bytes()
        return decode_block(cfg, data, expected_hash, model_id, self.bs)

    def write_block_file(self, path: Path | str, cfg: ref.Config, payload: BlockRecord) -> int:
        data = encode_block(cfg, payload)
        destination = Path(path)
        temporary = destination.with_name(destination.name + ".tmp")
        temporary.write_bytes(data)
        temporary.replace(destination)
        return len(data)


def prepare(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    toklib.write_fixture(directory, "tok-full", toklib.full_fixture())
    ref.export(MINI_S, SEED4, directory)
    # v2 native-dtype and sliding-window rebuild fixtures: the same exported weights under
    # configs whose window exceeds block_size 2, in f32 and bf16.
    wide = ref.metadata_fixture(MINI_S)
    wide["text_config"]["sliding_window"] = 4
    (directory / "mini-s-wide.json").write_text(json.dumps(wide, indent=1) + "\n")
    wide_bf16 = json.loads(json.dumps(wide))
    wide_bf16["dtype"] = "bfloat16"
    (directory / "mini-s-wide-bf16.json").write_text(json.dumps(wide_bf16, indent=1) + "\n")
    wide3_bf16 = ref.metadata_fixture(MINI_S)
    wide3_bf16["text_config"]["sliding_window"] = 3
    wide3_bf16["dtype"] = "bfloat16"
    (directory / "mini-s-wide3-bf16.json").write_text(json.dumps(wide3_bf16, indent=1) + "\n")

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
        "c2": body("name.", 4),
        "r1": body("Hello.", 4),
        "rstream": body("Hello.", 4, stream=True),
        "fail1": body("ace", 2),
        "t1": body("Hello.", 1),
        "mstream": body("Hello.", 4),
        "q1": body("delta", 1),
        "q2": body("echo", 1),
        "q3": body("foxtrot", 1),
        "q4": body("golf", 1),
        "q5": body("hotel", 1),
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


def expected_stream_events(tok, req, prompt, result, request_id):
    """Replicate the per-token streaming pipeline for exact frame comparison."""
    events = [{"id": request_id, "stream": True, "frame": s4.frame_role(request_id, MODEL), "final": False}]
    detok = toklib.Streaming(tok)
    splitter = s3.Splitter()
    think = {"open": False, "pending": ""}
    committed = ""
    pending = ""
    sent = ""
    reason = result["reason"]

    def emit_think(text, flush=False):
        nonlocal think
        if flush:
            state, deltas = s4.think_flush(think)
        else:
            state, deltas = s4.think_feed(think, text)
        think = state
        for kind, chunk in deltas:
            frame = s4.frame_reasoning(request_id, MODEL, chunk) if kind == "reasoning" else s4.frame_content(request_id, MODEL, chunk)
            events.append({"id": request_id, "stream": True, "frame": frame, "final": False})

    for token in result["tokens"]:
        delta = detok.add(token)
        _s, visible = splitter.feed(delta)
        pending += visible
        stop_at = s3.earliest_stop(pending, req["stop"])
        if stop_at >= 0:
            committed += pending[:stop_at]
            pending = ""
            reason = "stop-string"
            break
        keep = s3.stop_suffix_len(pending, req["stop"])
        if len(pending) > keep:
            committed += pending[:len(pending) - keep]
            pending = pending[len(pending) - keep:]
        if committed.startswith(sent) and len(committed) > len(sent):
            emit_think(committed[len(sent):])
            sent = committed
    if reason == "stop-string":
        pass
    else:
        stream_tail, _v = splitter.finish()
        final_text = committed + pending + stream_tail
        extra = final_text[len(sent):] if final_text.startswith(sent) else final_text
        emit_think(extra)
        emit_think("", flush=True)
    finish = wire_finish(reason)
    events.append({"id": request_id, "stream": True,
                   "frame": s4.frame_final(request_id, MODEL, finish, len(prompt), len(result["tokens"])), "final": True})
    events.append({"id": request_id, "stream": True, "frame": s4.frame_done(), "final": True})
    return events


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


def hot_view(blocks, nbytes, budget, hits, misses, stored, promoted, evictions,
             tail_hits=0, tail_tokens=0):
    return {"blocks": blocks, "bytes": nbytes, "budget": budget, "hits": hits, "misses": misses,
            "stored": stored, "promoted": promoted, "evictions": evictions,
            "tail_hits": tail_hits, "tail_tokens": tail_tokens}


def check_hot(rep, group, records, prefix, prompt, tokens, bs=2):
    """Hot (device-resident) block cache identity: commit fill, hot==disk digests, promotion,
    and LRU eviction under a three-block budget."""
    matched = (len(prompt) // bs) * bs
    matched_blocks = matched // bs
    committed = (len(prompt) + len(tokens)) // bs
    window = MINI_S.window
    rows = 0
    for kind in MINI_S.layers:
        rows += min(bs, window) if kind != "full" else bs
    block_bytes = rows * MINI_S.kv_heads * MINI_S.head_dim * 4 * 2
    rem = (len(prompt) + len(tokens)) % bs
    tail_rows = 0
    if rem > 0:
        for kind in MINI_S.layers:
            tail_rows += min(rem, window) if kind != "full" else rem
    tail_bytes = tail_rows * MINI_S.kv_heads * MINI_S.head_dim * 4 * 2
    budget = 1048576
    tiny_budget = 3 * block_bytes
    rep.check(group, f"{prefix}.commit.tokens", records.get(f"{prefix}.commit.tokens"), tokens)
    rep.check(group, f"{prefix}.lookup.matched", records.get(f"{prefix}.lookup.matched"), matched)
    rep.check(group, f"{prefix}.commit.hot", records.get(f"{prefix}.commit.hot"),
              hot_view(committed, committed * block_bytes + tail_bytes, budget, 0, 0, committed, 0, 0))
    rep.check(group, f"{prefix}.hot.restore.hot", records.get(f"{prefix}.hot.restore.hot"),
              hot_view(committed, committed * block_bytes + tail_bytes, budget, matched_blocks, 0,
                       committed, 0, 0))
    zeros = hot_view(0, 0, 0, 0, 0, 0, 0, 0)
    rep.check(group, f"{prefix}.disk.open.hot", records.get(f"{prefix}.disk.open.hot"), zeros)
    rep.check(group, f"{prefix}.disk.restore.hot", records.get(f"{prefix}.disk.restore.hot"), zeros)
    rep.check(group, f"{prefix}.digest_equal", records.get(f"{prefix}.digest_equal"), True)
    disk_digest = records.get(f"{prefix}.disk_digest")
    rep.check(group, f"{prefix}.digest_len", len(disk_digest or []), len(MINI_S.layers) * 2)
    for label in ("hot_digest", "promo_digest", "warm_digest", "tiny.first_digest", "tiny.second_digest"):
        rep.check(group, f"{prefix}.{label}", records.get(f"{prefix}.{label}"), disk_digest)
    rep.check(group, f"{prefix}.promo.open.hot", records.get(f"{prefix}.promo.open.hot"),
              hot_view(0, 0, budget, 0, 0, 0, 0, 0))
    rep.check(group, f"{prefix}.promo.restore.hot", records.get(f"{prefix}.promo.restore.hot"),
              hot_view(matched_blocks, matched_blocks * block_bytes, budget, 0, matched_blocks, 0,
                       matched_blocks, 0))
    rep.check(group, f"{prefix}.warm.restore.hot", records.get(f"{prefix}.warm.restore.hot"),
              hot_view(matched_blocks, matched_blocks * block_bytes, budget, matched_blocks,
                       matched_blocks, 0, matched_blocks, 0))
    rep.check(group, f"{prefix}.tiny.open.hot", records.get(f"{prefix}.tiny.open.hot"),
              hot_view(0, 0, tiny_budget, 0, 0, 0, 0, 0))
    capacity = tiny_budget // block_bytes
    rep.check(group, f"{prefix}.tiny.first.hot", records.get(f"{prefix}.tiny.first.hot"),
              hot_view(capacity, capacity * block_bytes, tiny_budget, 0, matched_blocks, 0,
                       matched_blocks, matched_blocks - capacity))
    rep.check(group, f"{prefix}.tiny.second.hot", records.get(f"{prefix}.tiny.second.hot"),
              hot_view(capacity, capacity * block_bytes, tiny_budget, capacity,
                       2 * matched_blocks - capacity, 0, 2 * matched_blocks - capacity,
                       2 * (matched_blocks - capacity)))
    rep.check(group, f"{prefix}.tiny.digest_equal", records.get(f"{prefix}.tiny.digest_equal"), True)


def check_hot_tail(rep, group, records, prefix, prompt, tokens, bs=6):
    """Hot partial-block tail: a commit past the last full block stores the trailing rows hot-only;
    a repeat prompt restores to one token before its end with identical tokens and close rows."""
    committed_blocks = (len(prompt) + len(tokens)) // bs
    rem = (len(prompt) + len(tokens)) % bs
    window = 4
    layers = MINI_S.layers
    def rows_of(pos):
        rows = 0
        for kind in layers:
            rows += min(pos, window) if kind != "full" else pos
        return rows
    unit = MINI_S.kv_heads * MINI_S.head_dim * 4 * 2
    block_bytes = rows_of(bs) * unit
    tail_bytes = rows_of(rem) * unit
    budget = 1048576
    rep.check(group, f"{prefix}.cold.tokens", records.get(f"{prefix}.cold.tokens"), tokens)
    rep.check(group, f"{prefix}.cold.hot", records.get(f"{prefix}.cold.hot"),
              hot_view(committed_blocks, committed_blocks * block_bytes + tail_bytes, budget, 0, 0,
                       committed_blocks, 0, 0))
    matched = len(prompt) - 1
    tail_used = matched - (len(prompt) // bs) * bs
    rep.check(group, f"{prefix}.warm.matched", records.get(f"{prefix}.warm.matched"), matched)
    rep.check(group, f"{prefix}.warm.pending", records.get(f"{prefix}.warm.pending"), len(prompt) - matched)
    rep.check(group, f"{prefix}.warm.restore.offset", records.get(f"{prefix}.warm.restore.offset"), matched)
    rep.check(group, f"{prefix}.warm.restore.tokens", records.get(f"{prefix}.warm.restore.tokens"), [])
    rep.check(group, f"{prefix}.warm.restore.hot", records.get(f"{prefix}.warm.restore.hot"),
              hot_view(committed_blocks, committed_blocks * block_bytes + tail_bytes, budget,
                       len(prompt) // bs, 0, committed_blocks, 0, 0, 1, tail_used))
    rep.check(group, f"{prefix}.warm.tokens", records.get(f"{prefix}.warm.tokens"), tokens)
    rep.check(group, f"{prefix}.warm.finish", records.get(f"{prefix}.warm.finish"),
              records.get(f"{prefix}.cold.finish"))
    cold_rows = records.get(f"{prefix}.cold.rows") or []
    warm_rows = records.get(f"{prefix}.warm.rows") or []
    rep.check(group, f"{prefix}.rows_count", [len(cold_rows), len(warm_rows)], [len(tokens) + 1] * 2)
    for i in range(min(len(cold_rows), len(warm_rows))):
        rep.close(group, f"{prefix}.warm_row.{i}", warm_rows[i], cold_rows[i], 1e-4, 1e-4)


def expected_tail_match(prompt_len, rows, bs=6, window=4):
    """Matched tokens a repeat prompt gets: full blocks of the prompt, plus the hot-tail rows
    when the record's trailing rows cover them and the prompt ends one token later."""
    base = (prompt_len // bs) * bs
    rest = prompt_len - base
    tail_r = rows - base
    if tail_r < 1 or rest < 1:
        return base
    common = min(rest, tail_r)
    if base + common >= prompt_len:
        common -= 1
    take_t = min(tail_r, window)
    if tail_r > window and common != tail_r:
        return base
    if common < 1 or common <= tail_r - take_t:
        return base
    return base + common


def check_hot_tails(rep, group, records, prefix, prompt_a, prompt_b, tokens_a, tokens_b, bs=6):
    """Concurrent hot tails: two slots commit different partial-block tails; both tails stay
    resident and each repeat prompt matches its own tail to one token before its end."""
    window = 4
    layers = MINI_S.layers
    def rows_of(pos):
        rows = 0
        for kind in layers:
            rows += min(pos, window) if kind != "full" else pos
        return rows
    unit = MINI_S.kv_heads * MINI_S.head_dim * 4 * 2
    budget = 1048576
    ra = len(prompt_a) + len(tokens_a)
    rb = len(prompt_b) + len(tokens_b)
    blocks = ra // bs + rb // bs
    tail_bytes = (rows_of(ra % bs) if ra % bs else 0) * unit + (rows_of(rb % bs) if rb % bs else 0) * unit
    rep.check(group, f"{prefix}.cold.tokens.a", records.get(f"{prefix}.cold.tokens.a"), tokens_a)
    rep.check(group, f"{prefix}.cold.tokens.b", records.get(f"{prefix}.cold.tokens.b"), tokens_b)
    rep.check(group, f"{prefix}.cold.tails", records.get(f"{prefix}.cold.tails"), 2)
    rep.check(group, f"{prefix}.cold.hot", records.get(f"{prefix}.cold.hot"),
              hot_view(blocks, blocks * rows_of(bs) * unit + tail_bytes, budget, 0, 0, blocks, 0, 0,
                       0, 0))
    for name, prompt, tokens, rows in (("a", prompt_a, tokens_a, ra), ("b", prompt_b, tokens_b, rb)):
        matched = expected_tail_match(len(prompt), rows, bs, window)
        rep.check(group, f"{prefix}.repeat.{name}.matched", records.get(f"{prefix}.repeat.{name}.matched"), matched)
        rep.check(group, f"{prefix}.repeat.{name}.pending", records.get(f"{prefix}.repeat.{name}.pending"),
                  len(prompt) - matched)
        rep.check(group, f"{prefix}.repeat.{name}.tokens", records.get(f"{prefix}.repeat.{name}.tokens"), tokens)
    rep.check(group, f"{prefix}.warm.tails", records.get(f"{prefix}.warm.tails"), 2)
    return 0


def check_shared_prefix(rep, group, records, prefix, tokens_c, tokens_q):
    """Shared-prefix deferral: a request sharing full blocks with a lane that has not finished
    prefilling waits until the blocks are committed mid-prefill, then restores them (matched 12
    of a 15-token prompt instead of 0); a held request whose client disconnects never reaches
    the server."""
    rep.check(group, f"{prefix}.after_submit.deferred", records.get(f"{prefix}.after_submit.deferred"), 1)
    rep.check(group, f"{prefix}.after_submit.requests", records.get(f"{prefix}.after_submit.requests"), 1)
    rep.check(group, f"{prefix}.tick1.deferred", records.get(f"{prefix}.tick1.deferred"), 1)
    rep.check(group, f"{prefix}.tick1.requests", records.get(f"{prefix}.tick1.requests"), 1)
    rep.check(group, f"{prefix}.tick2.deferred", records.get(f"{prefix}.tick2.deferred"), 0)
    rep.check(group, f"{prefix}.tick2.requests", records.get(f"{prefix}.tick2.requests"), 2)
    rep.check(group, f"{prefix}.tb.matched", records.get(f"{prefix}.tb.matched"), 12)
    rep.check(group, f"{prefix}.ta.tokens", records.get(f"{prefix}.ta.tokens"), tokens_c)
    rep.check(group, f"{prefix}.tb.tokens", records.get(f"{prefix}.tb.tokens"), tokens_c)
    rep.check(group, f"{prefix}.tb.deferred_after", records.get(f"{prefix}.tb.deferred_after"), 0)
    rep.check(group, f"{prefix}.cancel.deferred_before", records.get(f"{prefix}.cancel.deferred_before"), 1)
    rep.check(group, f"{prefix}.cancel.deferred_after", records.get(f"{prefix}.cancel.deferred_after"), 0)
    rep.check(group, f"{prefix}.cancel.tc.tokens", records.get(f"{prefix}.cancel.tc.tokens"), tokens_q)
    rep.check(group, f"{prefix}.cancel.td.present", records.get(f"{prefix}.cancel.td.present"), False)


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


def chain_hashes(tokens, bs, model=MODEL):
    out = []
    parent = None
    for block in range(len(tokens) // bs):
        h = chain_hash(model, parent, tokens[block * bs:(block + 1) * bs])
        out.append(h)
        parent = h
    return out


def stats_checked(rep, group, key, actual, expected):
    rep.check(group, key, stats_without_bytes(actual), stats_without_bytes(expected))


def check_cpu(records, directory):
    rep = Report()
    tok = s4.full_tok()
    cfg_text = (directory / "mini-s.json").read_text()
    quant_text = (directory / "mini-s.quant.json").read_text()
    bodies = json.loads((directory / "bodies.json").read_text())
    model_id = sha256(("fx\n" + cfg_text + "\n" + quant_text).encode()).hexdigest()
    other_id = sha256(("fx\n" + cfg_text + "\n" + '{"bits":5,"group_size":64,"mode":"affine"}').encode()).hexdigest()
    config_id = sha256(("fx\n" + cfg_text + "\n\n" + quant_text).encode()).hexdigest()
    model2_id = sha256(("fx2\n" + cfg_text + "\n" + quant_text).encode()).hexdigest()
    window = MINI_S.window

    def expected(name):
        req, prompt, result = expected_gen(tok, bodies[name])
        return req, prompt, result

    # identity
    group = "5/synthetic/invalidation"
    rep.check(group, "identity.model_id", records.get("identity.model_id"), model_id)
    rep.check(group, "identity.other_id", records.get("identity.other_id"), other_id)
    rep.check(group, "identity.config_id", records.get("identity.config_id"), config_id)
    rep.check(group, "identity.model2_id", records.get("identity.model2_id"), model2_id)
    rep.check(group, "identity.config_differs", records.get("identity.config_differs"), True)
    rep.check(group, "identity.quant_differs", records.get("identity.quant_differs"), True)
    rep.check(group, "identity.model_differs", records.get("identity.model_differs"), True)

    # blocks
    group = "5/synthetic/blocks"
    rep.check(group, "start_config", records.get("blocks.start_config"), "config")
    expected_rows, hashes1, hashes2 = blocks_rows_expected()
    for row in expected_rows:
        try:
            row["detail"] = json.dumps(json.loads(row["detail"]), separators=(",", ":"))
        except Exception:
            pass
    rep.check(group, "rows", records.get("blocks.rows"), expected_rows)
    rep.check(group, "lookup1_hashes", records.get("blocks.lookup1_hashes"), hashes1)
    rep.check(group, "lookup2_hashes", records.get("blocks.lookup2_hashes"), hashes2)

    # prefix-stats
    group = "5/synthetic/prefix-stats"
    store = PyPrefix(6, 32)
    req, prompt1, result = expected("p1")
    rep.check(group, "first_submit_matched", records.get("prefix.first_submit_matched"), 0)
    store.lookup(prompt1)
    rep.check(group, "a1.tokens", records.get("prefix.a1.tokens"), result["tokens"])
    rep.check(group, "a1.finish", records.get("prefix.a1.finish"), wire_finish(result["reason"]))
    store.commit(prompt1 + result["tokens"], len(prompt1) + len(result["tokens"]))
    stats_checked(rep, group, "after_commit", records.get("prefix.after_commit"), store.stats())
    after = records.get("prefix.after_commit")
    check_consistency(rep, group, "after_commit", after, records.get("prefix.after_commit_files"))
    partial = prompt1[:8]
    _hp, matched_partial = store.lookup(partial)
    rep.check(group, "partial_matched", records.get("prefix.partial_matched"), matched_partial)
    hashes_hit, matched_hit = store.lookup(prompt1)
    rep.check(group, "hit_matched", records.get("prefix.hit_matched"), matched_hit)
    rep.check(group, "hit_hashes", records.get("prefix.hit_hashes"), chain_hashes(prompt1, 6))
    store.restore(hashes_hit)
    rep.check(group, "restore_offset", records.get("prefix.restore_offset"), matched_hit)
    rep.check(group, "restore_lengths", records.get("prefix.restore_lengths"), [min(matched_hit, window), matched_hit])
    req2, prompt2, _ = expected("p2")
    _hm, matched_miss = store.lookup(prompt2)
    rep.check(group, "miss_matched", records.get("prefix.miss_matched"), matched_miss)
    rep.check(group, "miss_hashes_len", records.get("prefix.miss_hashes_len"), 0)
    stats_checked(rep, group, "after_lookups", records.get("prefix.after_lookups"), store.stats())
    rep.check(group, "chunk_error", records.get("prefix.chunk_error"), "cache-chunk")
    rep.check(group, "restore_range_offset", records.get("prefix.restore_range_offset"), "restore-range")
    # full-match case (bs 3)
    reqc, prompt_c, result_c = expected("c1")
    full = PyPrefix(3, 16)
    full.lookup(prompt_c)
    full.commit(prompt_c + result_c["tokens"], len(prompt_c) + len(result_c["tokens"]))
    rep.check(group, "full.first_tokens", records.get("prefix.full.first_tokens"), result_c["tokens"])
    rep.check(group, "full.first_finish", records.get("prefix.full.first_finish"), wire_finish(result_c["reason"]))
    stats_checked(rep, group, "full.first_stats", records.get("prefix.full.first_stats"), full.stats())
    full_hashes, full_matched = full.lookup(prompt_c)
    rep.check(group, "full.lookup_matched", records.get("prefix.full.lookup_matched"), full_matched)
    rep.check(group, "full.lookup_hashes", records.get("prefix.full.lookup_hashes"), full_hashes)
    full.restore(full_hashes)
    rep.check(group, "full.restore_range", records.get("prefix.full.restore_range"), "restore-range")
    second_hashes, matched_second = full.lookup(prompt_c)
    rep.check(group, "full.second_matched", records.get("prefix.full.second_matched"), matched_second - 3)
    full.restore(second_hashes[:-1])
    full.commit(prompt_c + result_c["tokens"], len(prompt_c) + len(result_c["tokens"]))
    rep.check(group, "full.second_offset", records.get("prefix.full.second_offset"), matched_second - 3)
    rep.check(group, "full.second_pending", records.get("prefix.full.second_pending"), 3)
    rep.check(group, "full.second_tokens", records.get("prefix.full.second_tokens"), result_c["tokens"])
    rep.check(group, "full.second_finish", records.get("prefix.full.second_finish"), wire_finish(result_c["reason"]))
    stats_checked(rep, group, "full.second_stats", records.get("prefix.full.second_stats"), full.stats())

    # persist-restart
    group = "5/synthetic/persist-restart"
    store = PyPrefix(6, 32)
    reqr, prompt_r, result_r = expected("r1")
    store.lookup(prompt_r)
    store.commit(prompt_r + result_r["tokens"], len(prompt_r) + len(result_r["tokens"]))
    rep.check(group, "before.tokens", records.get("restart.before.tokens"), result_r["tokens"])
    rep.check(group, "before.finish", records.get("restart.before.finish"), wire_finish(result_r["reason"]))
    stats_checked(rep, group, "before.stats", records.get("restart.before.stats"), store.stats())
    check_consistency(rep, group, "before", records.get("restart.before.stats"), records.get("restart.before.files"))
    store = store.reopened()
    stats_checked(rep, group, "reopen.stats", records.get("restart.reopen.stats"), store.stats())
    hashes, matched = store.lookup(prompt_r)
    rep.check(group, "submit.matched", records.get("restart.submit.matched"), matched)
    rep.check(group, "submit.offset", records.get("restart.submit.offset"), matched)
    rep.check(group, "submit.pending", records.get("restart.submit.pending"), len(prompt_r) - matched)
    store.restore(hashes)
    store.commit(prompt_r + result_r["tokens"], len(prompt_r) + len(result_r["tokens"]))
    rep.check(group, "after.tokens", records.get("restart.after.tokens"), result_r["tokens"])
    rep.check(group, "after.finish", records.get("restart.after.finish"), wire_finish(result_r["reason"]))
    stats_checked(rep, group, "after.stats", records.get("restart.after.stats"), store.stats())
    read_last_logits_check(rep, group, records.get("restart.after.logits"), tok, prompt_r, result_r["tokens"])
    events = records.get("restart.after.events") or []
    expected_doc = expected_document(tok, reqr, prompt_r, result_r, "r1")
    rep.check(group, "after.events", s4.norm_events(events), [["r1", False, True, ["json", expected_doc]]])
    # stream after restart
    reqs, prompt_s, result_s = expected("rstream")
    stream_hashes, matched_s = store.lookup(prompt_s)
    rep.check(group, "stream.matched", records.get("restart.stream.matched"), matched_s)
    store.restore(stream_hashes)
    store.commit(prompt_s + result_s["tokens"], len(prompt_s) + len(result_s["tokens"]))
    rep.check(group, "stream.tokens", records.get("restart.stream.tokens"), result_s["tokens"])
    rep.check(group, "stream.finish", records.get("restart.stream.finish"), wire_finish(result_s["reason"]))
    stats_checked(rep, group, "stream.stats", records.get("restart.stream.stats"), store.stats())
    stream_events = records.get("restart.stream.events") or []
    rep.check(group, "stream.events", s4.norm_events(stream_events),
              expected_norm_from(stream_events, expected_stream_events(tok, reqs, prompt_s, result_s, "rs")))
    s4.validate_stream(s4.norm_events(stream_events))
    # a failed request keeps only the prompt blocks committed during prefill; its generated
    # token is never committed
    reqf, prompt_f, result_f = expected("fail1")
    fstore = PyPrefix(6, 8)
    fstore.lookup(prompt_f)
    rep.check(group, "fail.steps_tokens", records.get("restart.fail.steps_tokens"), result_f["tokens"][:1])
    rep.check(group, "fail.events",
              s4.norm_events(records.get("restart.fail.events") or []),
              [["fail1", False, True, ["json", json.loads(s4.server_error_document("server-error"))]]])
    rep.check(group, "fail.finish", records.get("restart.fail.finish"), "error")
    fstore.commit(prompt_f, len(prompt_f))
    stats_checked(rep, group, "fail.stats", records.get("restart.fail.stats"), fstore.stats())
    check_consistency(rep, group, "fail", records.get("restart.fail.stats"), records.get("restart.fail.files"))

    # invalidation
    group = "5/synthetic/invalidation"
    invalid_store = PyPrefix(6, 32)
    invalid_store.invalidated = 1
    stats_checked(rep, group, "invalidate.stats", records.get("restart.invalidate.stats"), invalid_store.stats())
    rep.check(group, "invalidate.files_old", records.get("restart.invalidate.files_old"), {"files": 0, "bytes": 0})
    invalid_store.lookup(prompt_r)
    rep.check(group, "submit_matched", records.get("invalidate.submit_matched"), 0)
    invalid_store.commit(prompt_r + result_r["tokens"], len(prompt_r) + len(result_r["tokens"]))
    rep.check(group, "tokens", records.get("invalidate.tokens"), result_r["tokens"])
    rep.check(group, "finish", records.get("invalidate.finish"), wire_finish(result_r["reason"]))
    stats_checked(rep, group, "stats", records.get("invalidate.stats"), invalid_store.stats())
    check_consistency(rep, group, "invalidate", records.get("invalidate.stats"), records.get("invalidate.files_new"))
    if records.get("invalidate.stats", {}).get("invalidated") != 1:
        raise AssertionError("invalidation fixture did not stay invalidated")
    # malformed identity file
    bad_store = PyPrefix(6, 32)
    bad_store.lookup(prompt_r)
    bad_store.commit(prompt_r + result_r["tokens"], len(prompt_r) + len(result_r["tokens"]))
    stats_checked(rep, group, "badid.before.stats", records.get("badid.before.stats"), bad_store.stats())
    reopened_bad = PyPrefix(6, 32)
    reopened_bad.invalidated = 1
    stats_checked(rep, group, "badid.reopen.stats", records.get("badid.reopen.stats"), reopened_bad.stats())
    check_consistency(rep, group, "badid.reopen", records.get("badid.reopen.stats"), records.get("badid.reopen.files"))
    reopened_bad.lookup(prompt_r)
    rep.check(group, "badid.submit_matched", records.get("badid.submit_matched"), 0)
    reopened_bad.commit(prompt_r + result_r["tokens"], len(prompt_r) + len(result_r["tokens"]))
    rep.check(group, "badid.tokens", records.get("badid.tokens"), result_r["tokens"])
    rep.check(group, "badid.finish", records.get("badid.finish"), wire_finish(result_r["reason"]))
    stats_checked(rep, group, "badid.after.stats", records.get("badid.after.stats"), reopened_bad.stats())
    check_consistency(rep, group, "badid.after", records.get("badid.after.stats"), records.get("badid.after.files"))
    sized = PyPrefix(4, 32)
    sized.invalidated = 1
    stats_checked(rep, group, "badid.size_mismatch.stats", records.get("badid.size_mismatch.stats"), sized.stats())
    rep.check(group, "badid.size_mismatch.files", records.get("badid.size_mismatch.files"), {"files": 0, "bytes": 0})
    rep.check(group, "cache_config", records.get("invalidation.cache_config"), "cache-config")

    # corruption
    group = "5/synthetic/corruption"
    c_store = PyPrefix(2, 16)
    c_store.lookup(prompt_c)
    c_store.commit(prompt_c + result_c["tokens"], len(prompt_c) + len(result_c["tokens"]))
    stats_checked(rep, group, "before.stats", records.get("corrupt.before.stats"), c_store.stats())
    tokens_all = prompt_c + result_c["tokens"]
    total_blocks = len(tokens_all) // 2
    hashes = chain_hashes(tokens_all, 2)
    rep.check(group, "block_count", records.get("corrupt.block_count"), total_blocks)
    rep.check(group, "hashes", records.get("corrupt.hashes"), hashes[:total_blocks])
    if total_blocks < 9:
        raise AssertionError(f"corruption fixture needs 9 blocks, has {total_blocks}")
    bad = set(hashes[1:8])
    recovered = c_store.recover(bad, extra_bad=3)
    stats_checked(rep, group, "after.stats", records.get("corrupt.after.stats"), recovered.stats())
    check_consistency(rep, group, "after", records.get("corrupt.after.stats"), records.get("corrupt.after.files"))
    after_hashes, matched_after = recovered.lookup(tokens_all)
    rep.check(group, "after.matched", records.get("corrupt.after.matched"), matched_after)
    rep.check(group, "after.hashes", records.get("corrupt.after.hashes"), after_hashes)
    if after_hashes != [hashes[0]] or matched_after != 2:
        raise AssertionError("corruption cascade did not leave the first block")

    # exact binary layout, independent reader/writer and rejection fixtures
    case_dir = directory / "case-corrupt"
    valid_path = case_dir / "cache" / f"block-{hashes[0]}.bin"
    valid_bytes = valid_path.read_bytes()
    reader = PyPrefix(2, 16)
    decoded = reader.read_block_file(valid_path, MINI_S, hashes[0], model_id)
    rep.check(group, "layout.length", records.get("layout.length"), len(valid_bytes))
    rep.check(group, "layout.magic", records.get("layout.magic"), BLOCK_MAGIC.hex())
    rep.check(group, "layout.version", records.get("layout.version"), 2)
    rep.check(group, "layout.token_count", records.get("layout.token_count"), 2)
    rep.check(group, "layout.layer_count", records.get("layout.layer_count"), len(MINI_S.layers))
    rep.check(group, "layout.model_id", records.get("layout.model_id"), model_id)
    rep.check(group, "layout.hash", records.get("layout.hash"), hashes[0])
    rep.check(group, "layout.parent_flag", records.get("layout.parent_flag"), 0)
    rep.check(group, "layout.parent", records.get("layout.parent"), bytes(32).hex())
    rep.check(group, "layout.seq", records.get("layout.seq"), decoded["seq"])
    rep.check(group, "layout.tokens_offset", records.get("layout.tokens_offset"), FIXED_HEADER_BYTES)
    rep.check(group, "layout.descriptors_offset", records.get("layout.descriptors_offset"), FIXED_HEADER_BYTES + 8)
    rep.check(group, "layout.payload_offset", records.get("layout.payload_offset"),
              FIXED_HEADER_BYTES + 8 + 2 * LAYER_DESC_BYTES)
    rep.check(group, "layout.checksum_offset", records.get("layout.checksum_offset"), len(valid_bytes) - CHECKSUM_BYTES)
    expected_checksum = sha256(valid_bytes[:-CHECKSUM_BYTES]).hexdigest()
    rep.check(group, "layout.checksum", records.get("layout.checksum"), expected_checksum)
    rep.check(group, "layout.body_sha256", records.get("layout.body_sha256"), expected_checksum)
    tail_positions = min(2, MINI_S.window)
    rep.check(group, "layout.size_formula", len(valid_bytes), block_file_bytes(MINI_S, 2, "f32", tail_positions))
    rep.check(group, "layout.size_bound", len(valid_bytes) <= max_block_bytes(MINI_S, 2), True)
    rep.check(group, "layout.tokens", decoded["tokens"], tokens_all[:2])
    rep.check(group, "layout.parent_none", decoded["parent"], None)
    rep.check(group, "layout.desc0.kind", records.get("layout.desc0_kind"), 0)
    rep.check(group, "layout.desc0.dtype", records.get("layout.desc0_dtype"), 0)
    rep.check(group, "layout.desc0.value_dtype", records.get("layout.desc0_value_dtype"), 0)
    rep.check(group, "layout.desc1.kind", records.get("layout.desc1_kind"), 1)
    rep.check(group, "layout.desc1.dtype", records.get("layout.desc1_dtype"), 0)
    rep.check(group, "layout.desc1.value_dtype", records.get("layout.desc1_value_dtype"), 0)
    rep.check(group, "layout.desc1.positions", records.get("layout.desc1_positions"), tail_positions)
    rep.check(group, "layout.full_layers",
              [[layer["index"], layer["positions"], len(layer["keys"]), len(layer["values"])] for layer in decoded["full"]],
              [[1, 2, 2 * MINI_S.kv_heads * MINI_S.head_dim * 4, 2 * MINI_S.kv_heads * MINI_S.head_dim * 4]])
    rep.check(group, "layout.tail_layers",
              [[layer["index"], layer["positions"], len(layer["keys"]), len(layer["values"])] for layer in decoded["tail"]],
              [[0, tail_positions, tail_positions * MINI_S.kv_heads * MINI_S.head_dim * 4,
                tail_positions * MINI_S.kv_heads * MINI_S.head_dim * 4]])
    rep.check(group, "layout.encode_roundtrip", encode_block(MINI_S, decoded), valid_bytes)
    round_path = case_dir / "oracle-roundtrip.bin"
    written = reader.write_block_file(round_path, MINI_S, decoded)
    rep.check(group, "layout.python_writer_bytes", round_path.read_bytes(), valid_bytes)
    rep.check(group, "layout.python_writer_length", written, len(valid_bytes))
    round_path.unlink()
    fixtures_dir = case_dir / "fixtures"
    rep.check(group, "fixture.valid", (fixtures_dir / "valid.bin").read_bytes(), valid_bytes)
    rejections = [
        ("truncated.bin", hashes[1], BlockErrorCode.CHECKSUM),
        ("payload-flip.bin", hashes[2], BlockErrorCode.CHECKSUM),
        ("header-flip.bin", hashes[3], BlockErrorCode.CHECKSUM),
        ("wrong-magic.bin", hashes[4], BlockErrorCode.HEADER),
        ("wrong-version.bin", hashes[5], BlockErrorCode.HEADER),
        ("wrong-model.bin", hashes[6], BlockErrorCode.HEADER),
        ("empty.bin", hashes[7], BlockErrorCode.HEADER),
        ("oversized.bin", hashes[7], BlockErrorCode.OVERSIZED),
    ]
    for name, expected_hash, code in rejections:
        data = (fixtures_dir / name).read_bytes()
        try:
            decode_block(MINI_S, data, expected_hash, model_id, 2)
        except BlockFormatError as exc:
            rep.check(group, f"fixture.{name}", exc.code, code)
        else:
            rep.check(group, f"fixture.{name}", "accepted", code)
    # shape corruptions on the second prompt
    req2c, prompt_c2, result_c2 = expected("c2")
    s_store = PyPrefix(3, 16)
    s_store.lookup(prompt_c2)
    s_store.commit(prompt_c2 + result_c2["tokens"], len(prompt_c2) + len(result_c2["tokens"]))
    s_tokens_all = prompt_c2 + result_c2["tokens"]
    s_hashes = chain_hashes(s_tokens_all, 3)
    rep.check(group, "shape.hashes", records.get("shape.hashes"), s_hashes)
    if len(s_hashes) < 4:
        raise AssertionError(f"shape fixture needs 4 blocks, has {len(s_hashes)}")
    s_recovered = s_store.recover({s_hashes[1], s_hashes[2]}, extra_bad=0)
    stats_checked(rep, group, "shape.after.stats", records.get("shape.after.stats"), s_recovered.stats())
    check_consistency(rep, group, "shape.after", records.get("shape.after.stats"), records.get("shape.after.files"))
    sh_after, sh_matched = s_recovered.lookup(s_tokens_all)
    rep.check(group, "shape.after.matched", records.get("shape.after.matched"), sh_matched)
    rep.check(group, "shape.after.hashes", records.get("shape.after.hashes"), sh_after)
    # recovery capacity failure
    cap_store = PyPrefix(3, 16)
    cap_store.lookup(prompt_c)
    cap_store.commit(prompt_c + result_c["tokens"], len(prompt_c) + len(result_c["tokens"]))
    stats_checked(rep, group, "cap.before.stats", records.get("cap.before.stats"), cap_store.stats())
    cap_recovered = cap_store.recover(set(), extra_bad=0, capacity=3)
    stats_checked(rep, group, "cap.after.stats", records.get("cap.after.stats"), cap_recovered.stats())
    check_consistency(rep, group, "cap.after", records.get("cap.after.stats"), records.get("cap.after.files"))
    cap_hashes, cap_matched = cap_recovered.lookup(tokens_all)
    rep.check(group, "cap.after.matched", records.get("cap.after.matched"), cap_matched)
    rep.check(group, "cap.after.hashes", records.get("cap.after.hashes"), cap_hashes)
    cap_total = len(tokens_all) // 3
    if cap_matched != 9 or cap_recovered.corrupt != cap_total - 3:
        raise AssertionError(f"capacity recovery shape changed: matched={cap_matched} corrupt={cap_recovered.corrupt}")

    # bounded
    group = "5/synthetic/bounded"
    store = PyPrefix(6, 5)
    breqs = {}
    for name in ("b1", "b2", "b3"):
        breqs[name] = expected(name)
    for name in ("b1", "b2"):
        req, prompt, result = breqs[name]
        store.lookup(prompt)
        store.commit(prompt + result["tokens"], len(prompt) + len(result["tokens"]))
        if name == "b1":
            stats_checked(rep, group, "after_a.stats", records.get("bounded.after_a"), store.stats())
        if name == "b2":
            stats_checked(rep, group, "after_b.stats", records.get("bounded.after_b"), store.stats())
    req, prompt, result = breqs["b1"]
    _ht, touch_a = store.lookup(prompt)
    rep.check(group, "touch_a_matched", records.get("bounded.touch_a_matched"), touch_a)
    req, prompt3, result3 = breqs["b3"]
    store.lookup(prompt3)
    store.commit(prompt3 + result3["tokens"], len(prompt3) + len(result3["tokens"]))
    after_c = records.get("bounded.after_c")
    stats_checked(rep, group, "after_c.stats", after_c, store.stats())
    check_consistency(rep, group, "after_c", after_c, records.get("bounded.after_c_files"))
    if after_c["blocks"] > 5 or after_c["evictions"] < 1:
        raise AssertionError("bounded fixture did not evict above max_persisted")
    req, prompt_b, _ = breqs["b2"]
    _hb, matched_b = store.lookup(prompt_b)
    rep.check(group, "lookup_b", records.get("bounded.lookup_b"), matched_b)
    stats_checked(rep, group, "lookup_b_stats", records.get("bounded.lookup_b_stats"), store.stats())
    req, prompt_a, _ = breqs["b1"]
    _ha, matched_a = store.lookup(prompt_a)
    rep.check(group, "lookup_a", records.get("bounded.lookup_a"), matched_a)
    stats_checked(rep, group, "lookup_a_stats", records.get("bounded.lookup_a_stats"), store.stats())
    if matched_b != 0 or matched_a <= 0:
        raise AssertionError(f"bounded expectation shape changed: a={matched_a} b={matched_b}")

    # disk-failure
    group = "5/synthetic/disk-failure"
    df_store = PyPrefix(6, 32)
    req_da, prompt_da, result_da = expected("b1")
    df_store.lookup(prompt_da)
    df_store.commit(prompt_da + result_da["tokens"], len(prompt_da) + len(result_da["tokens"]))
    stats_checked(rep, group, "base.stats", records.get("diskfail.base.stats"), df_store.stats())
    base_files = records.get("diskfail.base.files")
    check_consistency(rep, group, "base", records.get("diskfail.base.stats"), base_files)
    base_digest = records.get("diskfail.base.digest")
    rep.check(group, "base.digest_shape", isinstance(base_digest, str) and len(base_digest) == 64, True)
    req_db, prompt_db, result_db = expected("r1")
    rep.check(group, "write.matched", records.get("diskfail.write.matched"), 0)
    df_store.lookup(prompt_db)
    stats_checked(rep, group, "write.after_submit", records.get("diskfail.write.after_submit"), df_store.stats())
    rep.check(group, "write.code", records.get("diskfail.write.code"), "cache-write")
    stats_checked(rep, group, "write.stats", records.get("diskfail.write.stats"), df_store.stats())
    check_consistency(rep, group, "write", records.get("diskfail.write.stats"), records.get("diskfail.write.files"))
    rep.check(group, "write.files_unchanged", records.get("diskfail.write.files"), base_files)
    rep.check(group, "write.existing_block_unchanged", records.get("diskfail.write.digest_after"), base_digest)
    df_store.commit(prompt_db + result_db["tokens"], len(prompt_db) + len(result_db["tokens"]))
    rep.check(group, "write.recover.code", records.get("diskfail.write.recover.code"), "")
    rep.check(group, "write.recover.tokens", records.get("diskfail.write.recover.tokens"), result_db["tokens"])
    rep.check(group, "write.recover.finish", records.get("diskfail.write.recover.finish"), wire_finish(result_db["reason"]))
    stats_checked(rep, group, "write.recover.stats", records.get("diskfail.write.recover.stats"), df_store.stats())
    check_consistency(rep, group, "write.recover", records.get("diskfail.write.recover.stats"),
                      records.get("diskfail.write.recover.files"))
    # delete failure mid-eviction
    ev_store = PyPrefix(6, 3)
    ev_store.lookup(prompt_r)
    ev_store.commit(prompt_r + result_r["tokens"], len(prompt_r) + len(result_r["tokens"]))
    stats_checked(rep, group, "evict.base.stats", records.get("diskfail.evict.base.stats"), ev_store.stats())
    ev_base_files = records.get("diskfail.evict.base.files")
    check_consistency(rep, group, "evict.base", records.get("diskfail.evict.base.stats"), ev_base_files)
    rep.check(group, "evict.sabotage", records.get("diskfail.evict.sabotage"), [True, True])
    req_e3, prompt_e3, result_e3 = breqs["b3"]
    ev_store.lookup(prompt_e3)
    stats_checked(rep, group, "evict.after_submit", records.get("diskfail.evict.after_submit"), ev_store.stats())
    rep.check(group, "evict.code", records.get("diskfail.evict.code"), "cache-remove")
    # The first prompt block is committed during prefill (evicting b1's oldest block); the next
    # mid-prefill commit evicts the sabotaged block whose removal fails and leaves the store as
    # it was after the first commit.
    ev_store.commit(prompt_e3[:6], 6)
    stats_checked(rep, group, "evict.stats", records.get("diskfail.evict.stats"), ev_store.stats())
    rep.check(group, "evict.files_restored", records.get("diskfail.evict.files"), ev_base_files)
    ev_store.commit(prompt_e3 + result_e3["tokens"], len(prompt_e3) + len(result_e3["tokens"]))
    rep.check(group, "evict.recover.code", records.get("diskfail.evict.recover.code"), "")
    rep.check(group, "evict.recover.tokens", records.get("diskfail.evict.recover.tokens"), result_e3["tokens"])
    rep.check(group, "evict.recover.finish", records.get("diskfail.evict.recover.finish"), wire_finish(result_e3["reason"]))
    stats_checked(rep, group, "evict.recover.stats", records.get("diskfail.evict.recover.stats"), ev_store.stats())
    check_consistency(rep, group, "evict.recover", records.get("diskfail.evict.recover.stats"),
                      records.get("diskfail.evict.recover.files"))
    if records.get("diskfail.evict.recover.stats", {}).get("evictions", 0) <= 0:
        raise AssertionError("eviction failure fixture did not evict on recovery")

    # pressure
    group = "5/synthetic/pressure"
    max_blocks = 12
    max_persisted = 4
    block_bytes = block_file_bytes(MINI_S, 6, "f32", min(6, window))
    if block_bytes > max_block_bytes(MINI_S, 6):
        raise AssertionError("exact block size exceeds the conservative bound")
    p_store = PyPrefix(6, max_persisted)
    preqs = {}
    for name in ("q1", "q2", "q3", "q4", "q5"):
        preqs[name] = expected(name)
    rows = records.get("pressure.rows") or []
    expected_names = ["q1", "q2", "touch_q1", "q3", "q4", "q5"]
    rep.check(group, "row_count", len(rows), len(expected_names))

    def check_row(index: int, name: str, matched: int | None = None) -> None:
        if index >= len(rows):
            return
        row = rows[index]
        rep.check(group, f"row{index}.name", row.get("name"), name)
        stats = row.get("stats", {})
        stats_checked(rep, group, f"row{index}.stats", stats, p_store.stats())
        files = row.get("files", {})
        check_consistency(rep, group, f"row{index}", stats, files)
        rep.check(group, f"row{index}.blocks_bound", stats.get("blocks", max_persisted + 1) <= max_persisted, True)
        rep.check(group, f"row{index}.file_bytes", files.get("bytes"), stats.get("blocks", 0) * block_bytes)
        pool = decode_pool(row.get("pool"))
        if pool is None:
            rep.check(group, f"row{index}.pool_shape", row.get("pool"), "PoolRecord")
            return
        rep.check(group, f"row{index}.pool_total_bound", pool["total"] <= max_blocks, True)
        rep.check(group, f"row{index}.pool_allocated", pool["allocated"], stats.get("blocks", 0) + 1)
        rep.check(group, f"row{index}.pool_free", pool["free"], pool["total"] - pool["allocated"])
        if matched is not None:
            rep.check(group, f"row{index}.matched", matched, records.get(f"pressure.{name}_matched"))

    def commit_row(index: int, name: str) -> None:
        req, prompt, result = preqs[name]
        p_store.lookup(prompt)
        p_store.commit(prompt + result["tokens"], len(prompt) + len(result["tokens"]))
        check_row(index, name)

    commit_row(0, "q1")
    commit_row(1, "q2")
    prompt_q1 = preqs["q1"][1]
    _ht, touch_match = p_store.lookup(prompt_q1)
    check_row(2, "touch_q1", matched=touch_match)
    commit_row(3, "q3")
    commit_row(4, "q4")
    commit_row(5, "q5")
    for name in ("q5", "q1", "q2"):
        req, prompt, _result = preqs[name]
        _h, matched = p_store.lookup(prompt)
        rep.check(group, f"lookup_{name}_matched", records.get(f"pressure.lookup_{name}_matched"), matched)
        stats_checked(rep, group, f"lookup_{name}_stats", records.get(f"pressure.lookup_{name}_stats"), p_store.stats())
    if records.get("pressure.lookup_q5_matched", 0) <= 0:
        raise AssertionError("pressure lookup did not hit a kept chain")
    if records.get("pressure.lookup_q2_matched") is None:
        raise AssertionError("pressure lookup q2 missing")

    # v2 native-dtype payloads and sliding-window rebuild across matched blocks
    group = "5/synthetic/window-rebuild"
    v2_blocks = (len(prompt_c) + len(result_c["tokens"])) // 2
    matched_v2 = (len(prompt_c) // 2) * 2
    if v2_blocks < 2 or matched_v2 < 2:
        raise AssertionError(f"window-rebuild fixture too short: blocks={v2_blocks} matched={matched_v2}")
    v2_modes = [
        ("v2f32", "mini-s-wide.json", "f32", 0, 4),
        ("v2bf16", "mini-s-wide-bf16.json", "bf16", 1, 4),
        ("v2bf16w3", "mini-s-wide3-bf16.json", "bf16", 1, 3),
    ]
    for mode, cfg_file, dtype, code, wide_window in v2_modes:
        cfg_text_m = (directory / cfg_file).read_text()
        if json.loads(cfg_text_m)["text_config"]["sliding_window"] != wide_window:
            raise AssertionError(f"{cfg_file} window mismatch")
        wide_cfg = replace(MINI_S, window=wide_window)
        rep.check(group, f"{mode}.cold_tokens", records.get(f"{mode}.cold_tokens"), result_c["tokens"])
        rep.check(group, f"{mode}.warm_tokens", records.get(f"{mode}.warm_tokens"), result_c["tokens"])
        cold_rows = records.get(f"{mode}.cold_rows")
        warm_rows = records.get(f"{mode}.warm_rows")
        rep.check(group, f"{mode}.row_count",
                  [len(cold_rows or []), len(warm_rows or [])],
                  [len(result_c["tokens"]) + 1, len(result_c["tokens"]) + 1])
        if isinstance(cold_rows, list) and isinstance(warm_rows, list):
            for i in range(min(len(cold_rows), len(warm_rows))):
                rep.close(group, f"{mode}.warm_row.{i}", warm_rows[i], cold_rows[i], 1e-6, 1e-6)
        rep.check(group, f"{mode}.matched", records.get(f"{mode}.matched"), matched_v2)
        rep.check(group, f"{mode}.restore_lengths", records.get(f"{mode}.restore_lengths"),
                  [min(matched_v2, wide_window), matched_v2])
        rep.check(group, f"{mode}.restore_dtypes", records.get(f"{mode}.restore_dtypes"), [dtype, dtype])
        tail_positions = min(2, wide_window)
        expected_bytes = block_file_bytes(wide_cfg, 2, dtype, tail_positions)
        if expected_bytes > max_block_bytes(wide_cfg, 2):
            raise AssertionError("exact block size exceeds the conservative bound")
        rep.check(group, f"{mode}.layout.version", records.get(f"{mode}.layout.version"), BLOCK_VERSION)
        rep.check(group, f"{mode}.layout.block_bytes", records.get(f"{mode}.layout.block_bytes"), expected_bytes)
        rep.check(group, f"{mode}.layout.desc0_kind", records.get(f"{mode}.layout.desc0_kind"), 0)
        rep.check(group, f"{mode}.layout.desc0_dtype", records.get(f"{mode}.layout.desc0_dtype"), code)
        rep.check(group, f"{mode}.layout.desc0_positions", records.get(f"{mode}.layout.desc0_positions"), 2)
        rep.check(group, f"{mode}.layout.desc1_kind", records.get(f"{mode}.layout.desc1_kind"), 1)
        rep.check(group, f"{mode}.layout.desc1_dtype", records.get(f"{mode}.layout.desc1_dtype"), code)
        rep.check(group, f"{mode}.layout.desc1_positions", records.get(f"{mode}.layout.desc1_positions"), tail_positions)
        rep.check(group, f"{mode}.files", records.get(f"{mode}.files"),
                  {"files": v2_blocks, "bytes": v2_blocks * expected_bytes})
        stale = records.get(f"{mode}.stale.stats") or {}
        rep.check(group, f"{mode}.stale.invalidated", stale.get("invalidated"), 1)
        rep.check(group, f"{mode}.stale.blocks", stale.get("blocks"), 0)
        rep.check(group, f"{mode}.stale.files", records.get(f"{mode}.stale.files"), {"files": 0, "bytes": 0})

    # hot-cache (device-resident block layer) and its partial-block tail
    group = "5/synthetic/hot-cache"
    _req_hc, prompt_hc, result_hc = expected("c1")
    check_hot(rep, group, records, "hotcache", prompt_hc, result_hc["tokens"])
    tail_group = "5/synthetic/hot-tail"
    _req_t, prompt_t, result_t = expected("t1")
    check_hot_tail(rep, tail_group, records, "hotcache-tail", prompt_t, result_t["tokens"])
    tails_group = "5/synthetic/hot-tail"
    _req_ta, prompt_ta, result_ta = expected("t1")
    _req_tb, prompt_tb, result_tb = expected("q3")
    check_hot_tails(rep, tails_group, records, "hotcache-tails", prompt_ta, prompt_tb,
                    result_ta["tokens"], result_tb["tokens"])
    sp_group = "5/synthetic/shared-prefix"
    _req_sp, prompt_sp, result_sp = expected("c1")
    _req_sq, prompt_sq, result_sq = expected("q1")
    check_shared_prefix(rep, sp_group, records, "shared-prefix", result_sp["tokens"], result_sq["tokens"])

    return finish(rep, ["5/synthetic/blocks", "5/synthetic/prefix-stats", "5/synthetic/persist-restart",
                        "5/synthetic/invalidation", "5/synthetic/corruption", "5/synthetic/bounded",
                        "5/synthetic/disk-failure", "5/synthetic/pressure", "5/synthetic/window-rebuild",
                        "5/synthetic/hot-cache", "5/synthetic/hot-tail", "5/synthetic/shared-prefix"])


def expected_norm_from(actual_events, expected_events):
    """Normalize expected frames exactly like s4.norm_events does for candidate events."""
    for event in expected_events:
        sig = s4.normalize_frame(event["frame"], bool(event["stream"]))
        if sig[0] == "bad":
            raise AssertionError(f"oracle produced a malformed frame: {event['frame']!r}")
    return s4.norm_events(expected_events)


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
    hot_group = "5/metal/hot-equivalence"
    ssd_group = "5/metal/ssd-equivalence"
    tok = s4.full_tok()
    bodies = json.loads((directory / "bodies.json").read_text())
    req, prompt, cpu_result = expected_gen(tok, bodies["mstream"])
    rel, absolute = 2e-2, 5e-2
    eos = [tok.special["<|eot|>"], tok.special["<|end_of_text|>"]]

    def check_rows(g, name, rows, tokens):
        if not isinstance(rows, list) or not isinstance(tokens, list):
            rep.check(g, f"{name}.shape", "bad", "lists")
            return False
        if len(rows) != len(tokens) + 1:
            rep.check(g, f"{name}.row_count", len(rows), len(tokens) + 1)
            return False
        model = s3.ReferenceModel(MINI_S, seed=SEED4)
        cache = model.cache()
        row = None
        for token in prompt:
            row = model.step(token, cache)
        ref_rows = [row]
        for token in tokens:
            ref_rows.append(model.step(token, cache))
        for i in range(len(tokens) + 1):
            rep.close(g, f"{name}.row.{i}", rows[i], ref_rows[i], rel, absolute)
        picks = []
        for i in range(len(tokens)):
            top = sorted(range(len(rows[i])), key=lambda k: (-rows[i][k], k))[0]
            picks.append(top)
        rep.check(g, f"{name}.tokens", tokens, picks)
        return True

    def check_finish(g, name, rows, tokens, finish, max_tokens):
        if len(tokens) == max_tokens:
            rep.check(g, f"{name}.finish", finish, "length")
        else:
            rep.check(g, f"{name}.finish", finish, "stop")
            if rows:
                last = rows[len(tokens)]
                top = sorted(range(len(last)), key=lambda k: (-last[k], k))[0]
                rep.check(g, f"{name}.eos", top in eos, True)

    def check_doc(g, name, events, tokens, finish, prompt_len, request_id="m1"):
        norm = s4.norm_events(events or [])
        if len(norm) != 1 or norm[0][3][0] != "json":
            rep.check(g, f"{name}.events", norm, "one completion doc")
            return
        doc = norm[0][3][1]
        s4.validate_completion(doc)
        text = tok.decode(tokens)
        reasoning, content = s4.split_text(text)
        expected_doc = {
            "id": f"chatcmpl-{request_id}", "object": "chat.completion", "model": MODEL,
            "choices": [{"index": 0, "message": {"role": "assistant", "content": content,
                                                 "reasoning_content": reasoning if reasoning else None,
                                                 "tool_calls": None},
                         "finish_reason": finish}],
            "usage": {"prompt_tokens": prompt_len, "completion_tokens": len(tokens),
                      "total_tokens": prompt_len + len(tokens)},
        }
        rep.check(g, f"{name}.doc", doc, expected_doc)

    def check_equivalence(g, name, restored_rows, restored_tokens, cold_rows, cold_tokens):
        rep.check(g, f"{name}.tokens_equal", restored_tokens, cold_tokens)
        if not isinstance(restored_rows, list) or not isinstance(cold_rows, list):
            rep.check(g, f"{name}.rows_shape", "bad", "lists")
            return
        if len(restored_rows) != len(cold_rows):
            rep.check(g, f"{name}.rows_count", len(restored_rows), len(cold_rows))
            return
        for i in range(len(cold_rows)):
            rep.close(g, f"{name}.equiv.row.{i}", restored_rows[i], cold_rows[i], rel, absolute)

    before_tokens = records.get("metal.before.tokens")
    before_rows = records.get("metal.before.step_logits")
    if check_rows(group, "before", before_rows, before_tokens):
        check_finish(group, "before", before_rows, before_tokens, records.get("metal.before.finish"), req["max_tokens"])
        check_doc(group, "before", records.get("metal.before.events"), before_tokens,
                  records.get("metal.before.finish"), len(prompt))
    before_stats = records.get("metal.before.stats", {})
    exp_before = {"hits": 0, "misses": 1, "evictions": 0, "stored": 3, "restored": 0,
                  "corrupt": 0, "invalidated": 0, "blocks": 3}
    rep.check(group, "before.stats", stats_without_bytes(before_stats), exp_before)
    rep.check(group, "reopen.stats", stats_without_bytes(records.get("metal.reopen.stats", {})),
              {"hits": 0, "misses": 0, "evictions": 0, "stored": 0, "restored": 0,
               "corrupt": 0, "invalidated": 0, "blocks": 3})
    expected_matched = (len(prompt) // 6) * 6
    rep.check(group, "submit.matched", records.get("metal.submit.matched"), expected_matched)
    rep.check(group, "submit.offset", records.get("metal.submit.offset"), expected_matched)
    rep.check(group, "submit.pending", records.get("metal.submit.pending"), len(prompt) - expected_matched)
    after_tokens = records.get("metal.after.tokens")
    after_rows = records.get("metal.after.step_logits")
    if check_rows(group, "after", after_rows, after_tokens):
        check_finish(group, "after", after_rows, after_tokens, records.get("metal.after.finish"), req["max_tokens"])
        check_doc(group, "after", records.get("metal.after.events"), after_tokens,
                  records.get("metal.after.finish"), len(prompt))
        if records.get("metal.after.finish") == "length" and len(after_tokens) != req["max_tokens"]:
            rep.check(group, "after.length", len(after_tokens), req["max_tokens"])
    after_stats = records.get("metal.after.stats", {})
    before_chain = chain_hashes(prompt + before_tokens, 6) if isinstance(before_tokens, list) else []
    after_chain = chain_hashes(prompt + after_tokens, 6) if isinstance(after_tokens, list) else []
    stored_before = set(before_chain[:3])
    new_blocks = [h for h in after_chain[2:] if h not in stored_before]
    exp_after = {"hits": 2, "misses": 0, "evictions": 0, "stored": len(new_blocks), "restored": 2,
                 "corrupt": 0, "invalidated": 0, "blocks": len(stored_before) + len(new_blocks)}
    rep.check(group, "after.stats", stats_without_bytes(after_stats), exp_after)

    # Hot (in-memory) restore equivalence: a second request on the same store restores the
    # matched blocks from the hot entries without a reopen; output must equal the cold first run.
    matched_blocks = expected_matched // 6
    hot_first_tokens = records.get("hot.first.tokens")
    hot_first_rows = records.get("hot.first.step_logits")
    if check_rows(hot_group, "first", hot_first_rows, hot_first_tokens):
        check_finish(hot_group, "first", hot_first_rows, hot_first_tokens, records.get("hot.first.finish"),
                     req["max_tokens"])
    rep.check(hot_group, "first.stats", stats_without_bytes(records.get("hot.first.stats", {})), exp_before)
    rep.check(hot_group, "submit.matched", records.get("hot.submit.matched"), expected_matched)
    rep.check(hot_group, "submit.offset", records.get("hot.submit.offset"), expected_matched)
    rep.check(hot_group, "submit.pending", records.get("hot.submit.pending"), len(prompt) - expected_matched)
    hot_second_tokens = records.get("hot.second.tokens")
    hot_second_rows = records.get("hot.second.step_logits")
    if check_rows(hot_group, "second", hot_second_rows, hot_second_tokens):
        check_finish(hot_group, "second", hot_second_rows, hot_second_tokens, records.get("hot.second.finish"),
                     req["max_tokens"])
        check_doc(hot_group, "second", records.get("hot.second.events"), hot_second_tokens,
                  records.get("hot.second.finish"), len(prompt), "h2")
        check_equivalence(hot_group, "second", hot_second_rows, hot_second_tokens, hot_first_rows, hot_first_tokens)
    exp_hot_second = {"hits": matched_blocks, "misses": 1, "evictions": 0, "stored": 3,
                      "restored": matched_blocks, "corrupt": 0, "invalidated": 0, "blocks": 3}
    rep.check(hot_group, "second.stats", stats_without_bytes(records.get("hot.second.stats", {})), exp_hot_second)

    # SSD restore equivalence: after committing to disk and reopening the store, the restored
    # request must equal the cold first run of the same store.
    ssd_warm_tokens = records.get("ssd.warm.tokens")
    ssd_warm_rows = records.get("ssd.warm.step_logits")
    if check_rows(ssd_group, "warm", ssd_warm_rows, ssd_warm_tokens):
        check_finish(ssd_group, "warm", ssd_warm_rows, ssd_warm_tokens, records.get("ssd.warm.finish"), req["max_tokens"])
    rep.check(ssd_group, "warm.stats", stats_without_bytes(records.get("ssd.warm.stats", {})), exp_before)
    rep.check(ssd_group, "reopen.stats", stats_without_bytes(records.get("ssd.reopen.stats", {})),
              {"hits": 0, "misses": 0, "evictions": 0, "stored": 0, "restored": 0,
               "corrupt": 0, "invalidated": 0, "blocks": 3})
    rep.check(ssd_group, "submit.matched", records.get("ssd.submit.matched"), expected_matched)
    rep.check(ssd_group, "submit.offset", records.get("ssd.submit.offset"), expected_matched)
    rep.check(ssd_group, "submit.pending", records.get("ssd.submit.pending"), len(prompt) - expected_matched)
    ssd_restored_tokens = records.get("ssd.restored.tokens")
    ssd_restored_rows = records.get("ssd.restored.step_logits")
    if check_rows(ssd_group, "restored", ssd_restored_rows, ssd_restored_tokens):
        check_finish(ssd_group, "restored", ssd_restored_rows, ssd_restored_tokens,
                     records.get("ssd.restored.finish"), req["max_tokens"])
        check_doc(ssd_group, "restored", records.get("ssd.restored.events"), ssd_restored_tokens,
                  records.get("ssd.restored.finish"), len(prompt), "s2")
        check_equivalence(ssd_group, "restored", ssd_restored_rows, ssd_restored_tokens, ssd_warm_rows, ssd_warm_tokens)
    exp_ssd_restored = {"hits": matched_blocks, "misses": 0, "evictions": 0, "stored": 0,
                        "restored": matched_blocks, "corrupt": 0, "invalidated": 0, "blocks": 3}
    rep.check(ssd_group, "restored.stats", stats_without_bytes(records.get("ssd.restored.stats", {})),
              exp_ssd_restored)
    metal_hot_group = "5/metal/hot-cache"
    _req_mh, prompt_mh, result_mh = expected_gen(tok, bodies["c1"])
    check_hot(rep, metal_hot_group, records, "hotcache-metal", prompt_mh, result_mh["tokens"])
    metal_tail_group = "5/metal/hot-tail"
    _req_mt, prompt_mt, result_mt = expected_gen(tok, bodies["t1"])
    check_hot_tail(rep, metal_tail_group, records, "hotcache-tail-metal", prompt_mt, result_mt["tokens"])
    _req_mta, prompt_mta, result_mta = expected_gen(tok, bodies["t1"])
    _req_mtb, prompt_mtb, result_mtb = expected_gen(tok, bodies["q3"])
    check_hot_tails(rep, metal_tail_group, records, "hotcache-tails-metal", prompt_mta, prompt_mtb,
                    result_mta["tokens"], result_mtb["tokens"])
    metal_sp_group = "5/metal/shared-prefix"
    _req_msp, prompt_msp, result_msp = expected_gen(tok, bodies["c1"])
    _req_msq, prompt_msq, result_msq = expected_gen(tok, bodies["q1"])
    check_shared_prefix(rep, metal_sp_group, records, "shared-prefix-metal",
                        result_msp["tokens"], result_msq["tokens"])
    return finish_report(rep, group, hot_group, ssd_group, metal_hot_group, metal_tail_group,
                         metal_sp_group)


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
