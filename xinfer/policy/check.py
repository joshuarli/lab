"""Judge one xinfer policy module offline against its donor on seeded traces."""

from argparse import ArgumentParser
from hashlib import sha256
import importlib
import json
from pathlib import Path
import random
import secrets
import signal
import subprocess
import sys
import tempfile
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import gate

DONOR = "5a4b22628d5b209bab020c29ee951bf2add16c44"
TOOLS = {
    "xsh": "9f55272c4278c83e35e980d66aa85973f3dc16eb019abd3678f0ab5806360b3e",
    "xsht": "e7b17672218d6034cd97ead7d480fcbb58334fc70faf0865e53b629c626b0f10",
}
TOOLS_HELP = "directory with the Linux arm64 xsh and xsht of XSH ba7e3f2c"
PUBLIC = [f"LAB-2-{index}" for index in range(12)]
REGRESSIONS = {"admission": [], "blocks": ["84b49c8cacedd4cd"]}
OPS = 90

ADMISSION = """use unit
type Op = {op: Str, id: Str, n: Int, paused: Bool, over: Bool}
type Trace = {slots: Int, ops: List[Op]}
type Row = {result: Str, first: List[Str], second: List[Str], waiting: List[Str], prefilling: List[Str], running: List[Str]}
pure code(result: Result[unit.State, Error]) -> Str {
  match result { Ok(_) => "ok", Err(e) => e.message }
}
for trace in json.read(p"traces.json")?.require(List[Trace])? {
  var state = match unit.start(trace.slots) {
    Ok(value) => value,
    Err(e) => {
      print (e.message)
      continue
    }
  }
  for op in trace.ops {
    var result = "ok"
    var first: List[Str] = []
    var second: List[Str] = []
    if op.op == "step" {
      let done = unit.step(state, op.paused, op.over)
      state = done.state
      first = done.aborted
      second = done.admitted
    } else if op.op == "abort" {
      state = unit.abort(state, op.id)
    } else if op.op == "fail" {
      let done = unit.fail_all(state)
      state = done.state
      first = done.failed
    } else {
      let next = if op.op == "submit" { unit.submit(state, op.id, op.n) } else if op.op == "prefilled" { unit.prefilled(state, op.id) } else { unit.finish(state, op.id) }
      result = code(next)
      state = next ?? state
    }
    print (json.encode(Row(result:, first:, second:, waiting: state.waiting, prefilling: state.prefilling, running: state.running))?)
  }
}
"""

BLOCKS = """use unit
type Op = {op: Str, block: Int, blocks: List[Int], tokens: List[Int], a: Int, b: Int, hash: Str}
type Trace = {block_size: Int, max_blocks: Int, initial: Int, model: Str, ops: List[Op]}
type Row = {result: Str, blocks: List[Int], hashes: List[Str], n: Int, stats: List[Int]}
for trace in json.read(p"traces.json")?.require(List[Trace])? {
  var state = match unit.start(trace.block_size, trace.max_blocks, trace.initial, trace.model) {
    Ok(value) => value,
    Err(e) => {
      print (e.message)
      continue
    }
  }
  for op in trace.ops {
    var result = "ok"
    var blocks: List[Int] = []
    var hashes: List[Str] = []
    var n = 0
    if op.op == "lookup" {
      let found = unit.lookup(state, op.tokens)?
      state = found.state
      blocks = found.blocks
      hashes = found.hashes
      n = found.tokens
    } else if op.op == "allocate" {
      let made = unit.allocate(state, op.a)
      state = made.state
      if made.blocks == null { result = "none" }
      blocks = made.blocks ?? []
    } else if op.op == "publish" {
      match unit.publish(state, op.blocks, op.tokens, op.a, op.b) {
        Ok(value) => { state = value },
        Err(e) => { result = e.message }
      }
    } else if op.op == "release" {
      let done = unit.release(state, op.blocks)
      state = done.state
      n = done.released
    } else if op.op == "evictable" {
      blocks = unit.evictable(state, op.a)
    } else {
      let done = if op.op == "acquire" { unit.acquire(state, op.block, op.hash) } else if op.op == "free" { unit.free(state, op.block) } else { unit.evict(state, op.block) }
      state = done.state
      result = if done.changed { "yes" } else { "no" }
    }
    let s = unit.stats(state)
    print (json.encode(Row(result:, blocks:, hashes:, n:, stats: [s.hits, s.misses, s.evictions, s.total, s.allocated, s.free]))?)
  }
}
"""


def admission(rng: random.Random, _donor: Path) -> tuple[dict, list]:
    slots = rng.choice([0, 1, 1, 2, 4, 4, 9])
    if slots < 1:
        return dict(slots=slots, ops=[]), ["slots"]
    waiting, prefilling, running, aborting = [], [], [], []
    ops, rows = [], []
    crowd = rng.random() < 0.4
    for count in range(OPS):
        known = waiting + prefilling + running
        kind = "submit" if crowd and count < 45 else rng.choices(
            ["submit", "abort", "step", "prefilled", "finish", "fail"], [8, 3, 6, 5, 4, 0.3])[0]
        pool = {"prefilled": prefilling, "finish": running}.get(kind, known)
        name = rng.choice(pool) if pool and rng.random() < (0.1 if kind == "submit" else 0.85) else f"r{rng.randrange(400)}"
        op = dict(op=kind, id=name, n=rng.choice([0, 1, 7, 4096]) if rng.random() < 0.3 else 5,
                  paused=rng.random() < 0.25, over=rng.random() < 0.2)
        result, first, second = "ok", [], []
        if kind == "submit":
            if name in known:
                result = "exists"
            elif len(waiting) >= max(4 * slots, 32):
                result = "queue-full"
            elif op["n"] < 1:
                result = "empty-prompt"
            else:
                waiting.append(name)
        elif kind == "abort":
            if name not in aborting:
                aborting.append(name)
        elif kind == "step":
            for gone in aborting:
                for queue in (waiting, prefilling, running):
                    if gone in queue:
                        queue.remove(gone)
                        first.append(gone)
            aborting.clear()
            while waiting and len(prefilling) + len(running) < slots:
                if (prefilling or running) and (op["paused"] or op["over"]):
                    break
                second.append(waiting.pop(0))
                prefilling.append(second[-1])
        elif kind == "fail":
            first = running + prefilling + waiting
            for queue in (waiting, prefilling, running):
                queue.clear()
        else:
            source, code = (prefilling, "not-prefilling") if kind == "prefilled" else (running, "not-running")
            if name not in source:
                result = code
            else:
                source.remove(name)
                if kind == "prefilled":
                    running.append(name)
        ops.append(op)
        rows.append(dict(result=result, first=first, second=second, waiting=waiting[:], prefilling=prefilling[:], running=running[:]))
    return dict(slots=slots, ops=ops), rows


def blocks(rng: random.Random, donor: Path) -> tuple[dict, list]:
    if str(donor) not in sys.path:
        sys.path.insert(0, str(donor))
    paged = importlib.import_module("donor_cache.paged_cache")
    paged.logger.disabled = True
    size, most = rng.choice([1, 2, 4, 4, 4]), rng.choice([1, 2, 6, 12, 300])
    initial, model = rng.choice([1, 2, 8, 256]), rng.choice(["", "glimmer", "glimmer"])
    head = dict(block_size=size, max_blocks=most, initial=initial, model=model)
    if size < 2:
        return head | dict(ops=[]), ["config"]
    ticks = iter(range(1, 10**9))
    paged.time = SimpleNamespace(time=lambda: next(ticks))
    cache = paged.PagedCacheManager(size, most, True, model, initial)
    ops, rows, held = [], [], []
    stem = [rng.randrange(3) for _ in range(size * 6)]
    for _ in range(OPS):
        kind = rng.choices(["lookup", "allocate", "publish", "acquire", "free", "release", "evict", "evictable"],
                           [6, 5, 6, 3, 4, 4, 3, 2])[0]
        ids = [block.block_id for block in cache.blocks]
        block = rng.choice(held) if held and rng.random() < 0.75 else rng.choice([*ids, -1, len(ids) + 3])
        keep = rng.randrange(len(stem) + 1)
        tokens = stem[:keep] + [rng.randrange(3) for _ in range(rng.randrange(size * 2))]
        op = dict(op=kind, block=block, blocks=[], tokens=[], a=0, b=0, hash="")
        row = dict(result="ok", blocks=[], hashes=[], n=0)
        if kind == "lookup":
            op["tokens"] = tokens
            found, row["n"] = cache.get_computed_blocks(tokens)
            row["blocks"] = [item.block_id for item in found]
            row["hashes"] = [item.block_hash.hex() for item in found]
        elif kind == "allocate":
            op["a"] = rng.choice([0, 1, 1, 2, 3, 7, 150])
            try:
                row["blocks"] = [item.block_id for item in cache.get_new_blocks(op["a"])]
                held += row["blocks"]
            except ValueError:
                row["result"] = "none"
        elif kind == "publish":
            chosen = rng.sample(held, min(len(held), rng.randrange(5)))
            chosen = list(dict.fromkeys(chosen))
            full = min(len(chosen), len(tokens) // size)
            op |= dict(blocks=chosen, tokens=tokens, b=full, a=rng.randrange(full + 1) if rng.random() < 0.3 else 0)
            if rng.random() < 0.08:
                op["b"] = len(chosen) + 1
            if rng.random() < 0.05:
                op["blocks"] = [*chosen, len(ids) + 2]
            if op["b"] > min(len(op["blocks"]), len(tokens) // size) or any(b >= len(ids) for b in op["blocks"]):
                row["result"] = "range"
            else:
                cache.cache_full_blocks([cache.blocks[b] for b in op["blocks"]], tokens, op["a"], op["b"])
        elif kind == "acquire":
            value = cache.blocks[block].block_hash if 0 <= block < len(ids) else None
            op["hash"] = value.hex() if value and rng.random() < 0.85 else "00" * 32
            row["result"] = "yes" if cache.acquire_cached_block(block, bytes.fromhex(op["hash"])) else "no"
        elif kind == "free":
            row["result"] = "yes" if cache.free_block(block) else "no"
        elif kind == "release":
            op["blocks"] = [rng.choice(held or [0]) for _ in range(rng.randrange(4))] + ([-1] if rng.random() < 0.1 else [])
            row["n"] = cache.release_for_eviction(op["blocks"])
        elif kind == "evict":
            row["result"] = "yes" if block >= 0 and cache.evict_block_permanently(block) else "no"
        else:
            op["a"] = rng.choice([0, 1, 3, 20])
            row["blocks"] = [item.block_id for item in cache.get_evictable_blocks(op["a"])]
        held = [b for b in dict.fromkeys(held) if b in cache.allocated_blocks]
        s = cache.stats
        row["stats"] = [s.hits, s.misses, s.evictions, s.total_blocks, s.allocated_blocks, s.free_blocks]
        ops.append(op)
        rows.append(row)
    for kind, code in (("allocate", "none"), ("publish", "range")):
        ops.append(dict(op=kind, block=0, blocks=[], tokens=[], a=-1, b=0, hash=""))
        rows.append(dict(result=code, blocks=[], hashes=[], n=0, stats=rows[-1]["stats"]))
    return head | dict(ops=ops), rows


UNITS = {"admission": (ADMISSION, admission), "blocks": (BLOCKS, blocks)}


def donor(repository: Path, folder: Path) -> None:
    package = folder / "donor_cache"
    package.mkdir()
    (package / "__init__.py").touch()
    for name in ("paged_cache", "interface", "stats"):
        source = subprocess.check_output(["git", "-C", str(repository), "show", f"{DONOR}:omlx/cache/{name}.py"])
        (package / f"{name}.py").write_bytes(source)


def judge(unit: str, module: bytes, seeds: list[str], tools: Path, repository: Path) -> str | None:
    """The first difference, or None when every row of every trace agrees."""
    driver, trace = UNITS[unit]
    scratch = gate.ROOT.parent / ".work/tmp"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as name:
        folder = Path(name)
        donor(repository, folder)
        for seed in seeds:
            one, rows = trace(random.Random(sha256(f"{unit}:{seed}".encode()).digest()), folder)
            kit = folder / f"kit-{seed}"
            kit.mkdir(mode=0o755)
            for tool, digest in TOOLS.items():
                binary = (tools / tool).read_bytes()
                gate.require(sha256(binary).hexdigest() == digest, f"wrong {tool} pin")
                (kit / tool).write_bytes(binary)
                (kit / tool).chmod(0o755)
            (kit / "unit.xsh").write_bytes(module)
            (kit / "main.xsh").write_text(driver)
            (kit / "traces.json").write_text(json.dumps([one]))
            for file in ("unit.xsh", "main.xsh", "traces.json"):
                (kit / file).chmod(0o644)
            folder.chmod(0o755)
            try:
                output = gate.run(kit)
            except ValueError as error:
                return str(error).replace("\\n", "\n")
            lines = output.decode().splitlines()
            wanted = [row if isinstance(row, str) else json.dumps(row, separators=(",", ":")) for row in rows]
            for index, want in enumerate(wanted):
                got = lines[index] if index < len(lines) else "nothing"
                if got != want and (isinstance(rows[index], str) or not got.startswith("{") or json.loads(got) != rows[index]):
                    setup = {key: value for key, value in one.items() if key != "ops"}
                    before = one["ops"][:index + 1]
                    return (f"seed {seed}, {setup}: operation {index} differs.\nwanted {want}\ngot    {got}\n"
                            f"operations so far:\n" + "\n".join(json.dumps(op) for op in before))
            if len(lines) != len(wanted):
                return f"seed {seed}: {len(lines)} rows, wanted {len(wanted)}"
    return None


def interruptible(main) -> None:
    try:
        main()
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        signal.raise_signal(signal.SIGINT)


def main() -> None:
    parser = ArgumentParser(description=__doc__, epilog=(
        "Example: check.py admission --tools DIR --fresh 40. "
        "Ctrl-C cancels the run and changes nothing (SIGINT, shell 130). A second interrupt may force exit."))
    parser.add_argument("unit", choices=UNITS, help="contract to judge the module by")
    parser.add_argument("--module", type=Path, help="default: UNIT.xsh in this directory")
    parser.add_argument("--tools", type=Path, required=True, help=TOOLS_HELP)
    parser.add_argument("--donor", type=Path, default=Path.home() / "repos/laputa-systems/omlx", help="oMLX clone that holds the pin")
    parser.add_argument("--fresh", type=int, default=0, help="also judge this many random seeds")
    options = parser.parse_args()
    module = (options.module or HERE / f"{options.unit}.xsh").read_bytes()
    seeds = PUBLIC + REGRESSIONS[options.unit] + [secrets.token_hex(8) for _ in range(options.fresh)]
    problem = judge(options.unit, module, seeds, options.tools, options.donor)
    if problem:
        raise SystemExit(problem)
    print(f"{options.unit}: {len(seeds)} traces agree")


if __name__ == "__main__":
    interruptible(main)
