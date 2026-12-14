"""Long-context, PLE/ANE, and mixed-role serving probe for Campaign 2.

Uses real repository source code (oMLX + shck + pytest-parallel) with a unique per-run nonce so
cold prefill tests genuinely process every token (cached_tokens == 0), plus distant-evidence
retrieval needles placed at the start, middle, and end of the context. The exit status is 1 if any cold or warm
needle is missed.
"""

import argparse
import concurrent.futures
import http.client
import json
import os
import pathlib
import re
import subprocess
import threading
import time
import urllib.parse
import urllib.request
import uuid

CHARS_PER_TOKEN = 3.5


def build_corpus() -> str:
    parts: list[str] = []
    omlx_roots = [
        root
        for lib in (pathlib.Path.home() / ".omlx" / "current" / "lib", pathlib.Path("/opt/homebrew/opt/omlx/libexec/lib"))
        for root in sorted(lib.glob("python3.*/site-packages/omlx"))
    ]
    if omlx_roots:
        for p in sorted(omlx_roots[0].rglob("*.py")):
            parts.append(f"\n\n### omlx/{p.relative_to(omlx_roots[0])}\n" + p.read_text(encoding="utf-8", errors="replace"))
    shck_root = pathlib.Path("~/repos/shck/crates").expanduser()
    if shck_root.is_dir():
        for p in sorted(shck_root.rglob("*.rs")):
            parts.append(f"\n\n### shck/{p.relative_to(shck_root)}\n" + p.read_text(encoding="utf-8", errors="replace"))
    return "".join(parts)


def host_snapshot() -> dict:
    snap: dict = {"time": round(time.time(), 1)}
    for key, cmd in (
        ("swap", ["/usr/sbin/sysctl", "-n", "vm.swapusage"]),
        ("pressure", ["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"]),
        ("load", ["/usr/sbin/sysctl", "-n", "vm.loadavg"]),
    ):
        snap[key] = subprocess.run(cmd, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()
    pids = subprocess.run(["/usr/sbin/lsof", "-t", "-sTCP:LISTEN", "-iTCP:8000"], check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.split()
    if pids:
        fp = subprocess.run(["/usr/bin/footprint", pids[0]], check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
        m = re.search(r"Footprint:\s+([\d.]+\s+\w+)", fp)
        snap["footprint"] = m.group(1) if m else None
        for cat in ("IOAccelerator", "IOSurface", "Malloc Large"):
            cm = re.search(rf"^\s*([\d.]+\s+\w+)\s+[\d.]+\s+\w+\s+[\d.]+\s+\w+\s+\d+\s+{cat}", fp, re.M)
            if cm:
                snap[cat.lower().replace(" ", "_")] = cm.group(1)
    return snap


def stream_req(url: str, model: str, messages: list[dict], max_tokens: int, thinking: bool = False, effort: str = "low") -> dict:
    kwargs: dict = {"enable_thinking": thinking}
    if thinking:
        kwargs["preserve_thinking"] = True
        kwargs["reasoning_effort"] = effort
    body = {
        "model": model, "messages": messages, "max_tokens": max_tokens,
        "temperature": 1.0, "top_p": 0.95, "top_k": 20,
        "stream": True, "stream_options": {"include_usage": True},
        "chat_template_kwargs": kwargs,
    }
    req = urllib.request.Request(url + "/chat/completions", data=json.dumps(body).encode(), method="POST",
                                 headers={"content-type": "application/json"})
    t0 = time.monotonic()
    first = None
    content_parts: list[str] = []
    reasoning_parts: list[str] = []
    usage: dict = {}
    finish_reason = None
    with urllib.request.urlopen(req, timeout=1800) as resp:
        for raw in resp:
            line = raw.decode().strip()
            if not line.startswith("data: ") or line == "data: [DONE]":
                continue
            chunk = json.loads(line[6:])
            usage = chunk.get("usage") or usage
            for choice in chunk.get("choices") or ():
                if choice.get("finish_reason"):
                    finish_reason = choice["finish_reason"]
                delta = choice.get("delta") or {}
                c = delta.get("content") or ""
                r = delta.get("reasoning_content") or delta.get("reasoning") or ""
                if c or r:
                    if first is None:
                        first = time.monotonic()
                    if c:
                        content_parts.append(c)
                    if r:
                        reasoning_parts.append(r)
    t1 = time.monotonic()
    if first is None or not usage:
        raise RuntimeError(f"empty stream or usage: {usage}")
    pt = usage["prompt_tokens"]
    gt = usage["completion_tokens"]
    cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
    return {
        "prompt_tokens": pt, "cached_tokens": cached, "generated_tokens": gt,
        "finish_reason": finish_reason,
        "ttft_s": round(first - t0, 2),
        "prefill_tok_s": round((pt - cached) / (first - t0), 1) if first > t0 and pt > cached else None,
        "eff_prefill_tok_s": round(pt / (first - t0), 1) if first > t0 else None,
        "decode_tok_s": round((gt - 1) / (t1 - first), 1) if t1 > first and gt > 1 else None,
        "wall_s": round(t1 - t0, 2),
        "content": "".join(content_parts),
        "reasoning_chars": sum(len(x) for x in reasoning_parts),
    }


def build_needle_prompt(corpus: str, target_tokens: int, offset: int = 0) -> tuple[str, dict[str, str]]:
    nonce = uuid.uuid4().hex[:10]
    needles = {
        "early": f"ALPHA-{nonce[:4]}-7391",
        "mid": f"BETA-{nonce[4:8]}-4826",
        "late": f"GAMMA-{nonce[6:]}-9153",
    }
    total_chars = int(target_tokens * CHARS_PER_TOKEN)
    if offset + total_chars > len(corpus):
        offset = 0
    chunk = corpus[offset:offset + total_chars]
    n = len(chunk)
    s1 = f"\n# AUDIT_MARKER_EARLY: key={needles['early']} owner=subsystem-a\n"
    s2 = f"\n# AUDIT_MARKER_MID: key={needles['mid']} owner=subsystem-b\n"
    s3 = f"\n# AUDIT_MARKER_LATE: key={needles['late']} owner=subsystem-c\n"
    text = (
        f"Run nonce: {nonce}\n"
        + chunk[:int(n * 0.05)] + s1
        + chunk[int(n * 0.05):int(n * 0.50)] + s2
        + chunk[int(n * 0.50):int(n * 0.95)] + s3
        + chunk[int(n * 0.95):]
    )
    return text, needles


def parse_size_gb(text: str | None) -> float | None:
    if not text:
        return None
    m = re.match(r"([\d.]+)\s*(\w+)", text.strip())
    if not m:
        return None
    val = float(m.group(1))
    unit = m.group(2).upper()
    if unit == "GB":
        return val
    if unit == "MB":
        return val / 1024.0
    if unit == "KB":
        return val / (1024.0 * 1024.0)
    if unit == "B":
        return val / (1024.0 ** 3)
    return None


class FootprintSampler:
    def __init__(self, interval_s: float = 1.0) -> None:
        self.interval_s = interval_s
        self.stop_event = threading.Event()
        self.samples: list[dict] = []
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> "FootprintSampler":
        self._thread.start()
        return self

    def _run(self) -> None:
        while not self.stop_event.is_set():
            self.samples.append(host_snapshot())
            self.stop_event.wait(self.interval_s)

    def stop(self) -> dict:
        self.stop_event.set()
        self._thread.join(5.0)
        fps = [v for s in self.samples if (v := parse_size_gb(s.get("footprint"))) is not None]
        ioa = [v for s in self.samples if (v := parse_size_gb(s.get("ioaccelerator"))) is not None]
        pressures = [int(s["pressure"]) for s in self.samples if str(s.get("pressure", "")).isdigit()]
        return {
            "sample_count": len(self.samples),
            "interval_s": self.interval_s,
            "peak_footprint_gb": round(max(fps), 2) if fps else None,
            "min_footprint_gb": round(min(fps), 2) if fps else None,
            "peak_ioaccelerator_gb": round(max(ioa), 2) if ioa else None,
            "max_pressure": max(pressures) if pressures else None,
        }


def run_cancel_probe(url: str, model: str, corpus: str) -> list[dict]:
    parsed = urllib.parse.urlparse(url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 8000
    base_path = parsed.path.rstrip("/")
    results: list[dict] = []

    text, _ = build_needle_prompt(corpus, 45000, offset=10000)
    prefill_body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "Summarize:\n\n" + text}],
        "max_tokens": 64,
        "stream": True,
        "chat_template_kwargs": {"enable_thinking": False},
    }).encode()
    conn = http.client.HTTPConnection(host, port, timeout=5.0)
    t0 = time.monotonic()
    aborted_stage = None
    tokens_before_abort = 0
    http_status = None
    try:
        conn.request("POST", base_path + "/chat/completions", body=prefill_body,
                     headers={"content-type": "application/json"})
        resp = conn.getresponse()
        http_status = resp.status
        for raw in resp:
            line = raw.decode(errors="replace").strip()
            if not line.startswith("data: ") or line == "data: [DONE]":
                continue
            chunk = json.loads(line[6:])
            for choice in chunk.get("choices") or ():
                delta = choice.get("delta") or {}
                if delta.get("content") or delta.get("reasoning_content") or delta.get("reasoning"):
                    tokens_before_abort += 1
                    break
            if tokens_before_abort:
                break
        aborted_stage = "completed_or_first_token"
    except TimeoutError:
        aborted_stage = "mid-prefill"
    finally:
        conn.close()
    abort_elapsed = round(time.monotonic() - t0, 2)
    time.sleep(1.0)
    t_rec = time.monotonic()
    rec1 = stream_req(url, model, [{"role": "user", "content": "Reply with exactly: OK"}], 16, thinking=False)
    rec1.pop("content", None)
    results.append({
        "kind": "active-cancel-mid-prefill",
        "http_status": http_status,
        "aborted_stage": aborted_stage,
        "tokens_before_abort": tokens_before_abort,
        "abort_elapsed_s": abort_elapsed,
        "recovery_wall_s": round(time.monotonic() - t_rec, 2),
        "recovery": rec1,
        "host": host_snapshot(),
    })

    decode_body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "Write a 1500-word detailed essay explaining how Unix shells parse heredocs, pipelines, and quoting."}],
        "max_tokens": 2048,
        "stream": True,
        "chat_template_kwargs": {"enable_thinking": False},
    }).encode()
    conn2 = http.client.HTTPConnection(host, port, timeout=60.0)
    t0 = time.monotonic()
    chunks = 0
    finish_reason = None
    aborted_decode = False
    try:
        conn2.request("POST", base_path + "/chat/completions", body=decode_body,
                      headers={"content-type": "application/json"})
        resp2 = conn2.getresponse()
        for raw in resp2:
            line = raw.decode(errors="replace").strip()
            if not line.startswith("data: ") or line == "data: [DONE]":
                continue
            chunk = json.loads(line[6:])
            for choice in chunk.get("choices") or ():
                if choice.get("finish_reason"):
                    finish_reason = choice["finish_reason"]
            chunks += 1
            if chunks >= 15:
                aborted_decode = True
                break
    finally:
        conn2.close()
    abort_decode_s = round(time.monotonic() - t0, 2)
    time.sleep(0.5)
    t_rec2 = time.monotonic()
    rec2 = stream_req(url, model, [{"role": "user", "content": "Reply with exactly: OK"}], 16, thinking=False)
    rec2.pop("content", None)
    results.append({
        "kind": "active-cancel-mid-decode",
        "aborted_mid_stream": aborted_decode and finish_reason is None,
        "chunks_before_abort": chunks,
        "finish_reason_before_abort": finish_reason,
        "abort_elapsed_s": abort_decode_s,
        "recovery_wall_s": round(time.monotonic() - t_rec2, 2),
        "recovery": rec2,
        "host": host_snapshot(),
    })
    return results


def run_single(url: str, model: str, corpus: str, target_tokens: int, label: str, offset: int = 0,
               thinking: bool = False, effort: str = "low", sample_interval_s: float = 0.0) -> dict:
    text, needles = build_needle_prompt(corpus, target_tokens, offset)
    messages = [{
        "role": "user",
        "content": (
            "Read the following codebase excerpt carefully. Find the three AUDIT_MARKER keys "
            "(EARLY, MID, LATE) embedded in comments and return them verbatim on one line as "
            "`EARLY=<key> MID=<key> LATE=<key>`, followed by a 2-sentence summary of the main modules.\n\n"
            + text
        ),
    }]
    before = host_snapshot()
    sampler = FootprintSampler(sample_interval_s).start() if sample_interval_s > 0 else None
    try:
        cold = stream_req(url, model, messages, 256, thinking=thinking, effort=effort)
        mid_snap = host_snapshot()
        cold_text = cold.pop("content")
        hits = {k: (v in cold_text) for k, v in needles.items()}

        messages.append({"role": "assistant", "content": cold_text})
        messages.append({
            "role": "user",
            "content": "Repeat only the MID key verbatim and name one function from the early part of the excerpt.",
        })
        warm = stream_req(url, model, messages, 128, thinking=thinking, effort=effort)
        warm_text = warm.pop("content")
        warm_hit = needles["mid"] in warm_text
        after = host_snapshot()
    finally:
        continuous = sampler.stop() if sampler is not None else None
    out = {
        "label": label, "target_tokens": target_tokens, "thinking": thinking, "effort": effort,
        "cold": cold, "cold_needle_hits": hits, "cold_all_hit": all(hits.values()),
        "warm": warm, "warm_mid_hit": warm_hit,
        "host_before": before, "host_mid": mid_snap, "host_after": after,
    }
    if continuous is not None:
        out["continuous_footprint"] = continuous
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model")
    parser.add_argument("--url", default="http://127.0.0.1:8000/v1")
    parser.add_argument("--tokens", type=int, nargs="+", default=[32000, 64000])
    parser.add_argument("--label", default="c2-probe")
    parser.add_argument("--thinking", action="store_true")
    parser.add_argument("--effort", default="low")
    parser.add_argument("--concurrent-short", action="store_true",
                        help="Run a concurrent short 512-tok decode lane during the cold prefill")
    parser.add_argument("--sample-interval", type=float, default=0.0,
                        help="Continuously sample server footprint every N seconds during the run")
    parser.add_argument("--cancel-probe", action="store_true",
                        help="Run active mid-prefill and mid-decode cancellation probes")
    args = parser.parse_args()

    corpus = build_corpus()
    print(json.dumps({"corpus_chars": len(corpus), "est_max_tokens": int(len(corpus) / CHARS_PER_TOKEN)}), flush=True)
    if args.cancel_probe:
        for entry in run_cancel_probe(args.url, args.model, corpus):
            print(json.dumps(entry), flush=True)
        return 0
    missed_needles = False
    for idx, tok in enumerate(args.tokens):
        if args.concurrent_short:
            short_msgs = [{"role": "user", "content": "Write a concise Python implementation of a ring buffer with unit tests."}]
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                f_long = pool.submit(run_single, args.url, args.model, corpus, tok, args.label, idx * 50000, args.thinking, args.effort, args.sample_interval)
                time.sleep(2.0)
                f_short = pool.submit(stream_req, args.url, args.model, short_msgs, 512, False, "low")
                res_short = f_short.result()
                res_short.pop("content", None)
                res_long = f_long.result()
            res_long["concurrent_short"] = res_short
            print(json.dumps(res_long), flush=True)
            res = res_long
        else:
            res = run_single(args.url, args.model, corpus, tok, args.label, idx * 50000, args.thinking, args.effort, args.sample_interval)
            print(json.dumps(res), flush=True)
        missed_needles = missed_needles or not (res["cold_all_hit"] and res["warm_mid_hit"])
    return 1 if missed_needles else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        os._exit(130)
