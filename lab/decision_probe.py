"""Latency and label-accuracy probe for a native oMLX decision model (`/v1/systemone`).

Each request is one ticket state plus typed questions with known labels. Cases cycle through the labeled
tickets; the 2k states prepend unrelated log lines so the ticket must be found. Warm-up requests are excluded
from the summary and failures are counted. One JSON object per request goes to --out; the summary prints as JSON.
The exit status is 1 if any request failed or any answer was malformed.

    python3 lab/decision_probe.py --model clef-flash-oQ4e --port 8001 --shape short-3q --repeats 15 --out FILE.jsonl
"""

import argparse
import http.client
import json
import math
import statistics
import sys
import time

TICKETS = [
    ("Checkout returns HTTP 500 for every customer since the 14:05 deploy. Revenue is stopped.",
     {"urgent": True, "category": "outage", "severity": 3}),
    ("Could you add a dark mode toggle to the settings page? No rush, just a nice-to-have idea.",
     {"urgent": False, "category": "feature", "severity": 0}),
    ("I was charged twice for my March subscription and need one of the charges refunded.",
     {"urgent": False, "category": "billing", "severity": 1}),
    ("Our production database ran out of disk and all writes are failing across the EU region.",
     {"urgent": True, "category": "outage", "severity": 3}),
    ("The export button on the reports page is misaligned by a few pixels on Safari.",
     {"urgent": False, "category": "bug", "severity": 0}),
    ("Search results ignore the date filter, so analysts see stale rows. A workaround exists.",
     {"urgent": False, "category": "bug", "severity": 1}),
    ("Please upgrade our plan from Team to Business and send the new invoice to finance.",
     {"urgent": False, "category": "billing", "severity": 0}),
    ("Login works but the session expires every minute for all SSO users in our company.",
     {"urgent": True, "category": "bug", "severity": 2}),
]
QUESTIONS = {
    "urgent": {"type": "noul", "instructions": "Does this ticket need attention within the hour?"},
    "category": {"type": "choice", "instructions": "What kind of ticket is this?",
                 "criteria": {"outage": "A service is down or broken for many users",
                              "bug": "A defect with limited impact",
                              "billing": "Payments, invoices or plans",
                              "feature": "A request for new functionality"}},
    "severity": {"type": "score", "instructions": "How severe is the customer impact?",
                 "criteria": ["No impact", "Minor inconvenience", "Major degradation", "Total outage"]},
}
LOG_LINE = "{:05d} INFO worker-{} heartbeat ok queue={} latency_ms={} cache=warm region=us-east\n"
SHAPES = {
    "short-1q": (0, ["urgent"]),
    "short-3q": (0, ["urgent", "category", "severity"]),
    "2k-1q": (2048, ["urgent"]),
    "2k-3q": (2048, ["urgent", "category", "severity"]),
}
LOG_LINE_TOKENS = 28


def build_state(ticket: str, filler_tokens: int, index: int) -> str:
    lines = max(filler_tokens // LOG_LINE_TOKENS, 0)
    filler = "".join(LOG_LINE.format(index * 1000 + n, n % 7, n % 13, 3 + n % 11) for n in range(lines))
    return f"{filler}\nCUSTOMER TICKET: {ticket}" if filler else f"CUSTOMER TICKET: {ticket}"


def build_case(shape: str, index: int) -> tuple[dict, dict]:
    filler_tokens, names = SHAPES[shape]
    ticket, labels = TICKETS[index % len(TICKETS)]
    body = {"state": build_state(ticket, filler_tokens, index), "questions": {name: QUESTIONS[name] for name in names}}
    return body, {name: labels[name] for name in names}


def grade(answers: dict, labels: dict) -> dict[str, bool]:
    results = {}
    for name, label in labels.items():
        answer = answers[name]
        if answer["type"] == "noul":
            results[name] = (answer["noul"] > 0.5) == label
        elif answer["type"] == "choice":
            results[name] = answer["choice"] == label
        else:
            results[name] = round(answer["score"]) == label
    return results


def malformed(answers: dict, names: list[str]) -> str | None:
    if sorted(answers) != sorted(names):
        return f"answered {sorted(answers)} for questions {sorted(names)}"
    for name, answer in answers.items():
        if answer["type"] == "noul":
            values = [answer["noul"]]
            if not 0 <= answer["noul"] <= 1:
                return f"{name}: noul probability {answer['noul']} outside [0, 1]"
        else:
            values = list(answer["probabilities"].values())
            if abs(sum(values) - 1) > 0.002:
                return f"{name}: probabilities sum to {sum(values)}"
        if not all(math.isfinite(value) for value in values):
            return f"{name}: non-finite probability"
    return None


def post(host: str, port: int, model: str, body: dict, timeout: float) -> tuple[int, dict, float]:
    connection = http.client.HTTPConnection(host, port, timeout=timeout)
    started = time.perf_counter()
    try:
        connection.request("POST", "/v1/systemone", json.dumps({"model": model, **body}),
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        payload = json.loads(response.read())
        return response.status, payload, time.perf_counter() - started
    finally:
        connection.close()


def run_request(args, shape: str, index: int, warmup: bool) -> dict:
    body, labels = build_case(shape, index)
    row = {"shape": shape, "index": index, "warmup": warmup, "questions": len(labels), "ok": False}
    try:
        status, payload, elapsed = post(args.host, args.port, args.model, body, args.timeout)
    except (OSError, http.client.HTTPException, ValueError) as error:
        return {**row, "error": f"{type(error).__name__}: {error}"}
    row["status"], row["seconds"] = status, round(elapsed, 4)
    if status != 200:
        return {**row, "error": payload}
    problem = malformed(payload["answers"], list(labels))
    row["input_tokens"] = payload["usage"]["input_tokens"]
    row["output_tokens"] = payload["usage"]["output_tokens"]
    if problem:
        return {**row, "error": problem}
    row["correct"] = grade(payload["answers"], labels)
    row["answers"] = payload["answers"]
    row["ok"] = True
    return row


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, math.ceil(fraction * len(ordered)) - 1)]


def summarize(rows: list[dict]) -> dict:
    measured = [row for row in rows if not row["warmup"]]
    good = [row for row in measured if row["ok"]]
    summary = {"requests": len(measured), "failures": len(measured) - len(good)}
    if not good:
        return summary
    times = [row["seconds"] for row in good]
    decisions = sum(row["questions"] for row in good)
    graded = [flag for row in good for flag in row["correct"].values()]
    summary.update({
        "input_tokens": statistics.median(row["input_tokens"] for row in good),
        "questions": good[0]["questions"],
        "p50_s": round(statistics.median(times), 4),
        "p95_s": round(percentile(times, 0.95), 4),
        "max_s": round(max(times), 4),
        "decisions_per_s": round(decisions / sum(times), 2),
        "accuracy": round(sum(graded) / len(graded), 3),
        "graded_decisions": len(graded),
        "output_tokens": sum(row["output_tokens"] for row in good),
    })
    return summary


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--shape", choices=sorted(SHAPES), required=True)
    parser.add_argument("--repeats", type=int, default=15)
    parser.add_argument("--warmup", type=int, default=2)
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    rows = [run_request(args, args.shape, i, warmup=i < args.warmup) for i in range(args.warmup + args.repeats)]
    with open(args.out, "w") as out:
        for row in rows:
            out.write(json.dumps(row) + "\n")
    summary = summarize(rows)
    print(json.dumps({"model": args.model, "shape": args.shape, **summary}))
    return 1 if summary["failures"] or any(not row["ok"] for row in rows) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
