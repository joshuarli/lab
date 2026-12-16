import http.server
import json
import threading

import pytest

import decision_probe


class StubDecisionServer(http.server.BaseHTTPRequestHandler):
    mode = "correct"

    def log_message(self, *args):
        pass

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.mode == "reject":
            self.reply(413, {"detail": "too long"})
            return
        answers = {}
        for name, question in request["questions"].items():
            label = next(labels[name] for ticket, labels in decision_probe.TICKETS
                         if ticket in request["state"] and name in labels)
            if question["type"] == "noul":
                answers[name] = {"type": "noul", "noul": 0.9 if label else 0.1}
            elif question["type"] == "choice":
                options = sorted(question["criteria"])
                probabilities = {key: (0.7 if key == label else 0.1) for key in options}
                if self.mode == "unnormalized":
                    probabilities = {key: 0.5 for key in options}
                answers[name] = {"type": "choice", "choice": label, "confidence": 0.7, "probabilities": probabilities}
            else:
                levels = {str(i): (0.7 if i == label else 0.1) for i in range(len(question["criteria"]))}
                answers[name] = {"type": "score", "score": float(label), "confidence": 0.7, "probabilities": levels}
        self.reply(200, {"model": request["model"], "answers": answers, "usage": {"input_tokens": 321, "output_tokens": 0}})

    def reply(self, status, payload):
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def probe(tmp_path, mode, shape="short-3q", repeats=4):
    StubDecisionServer.mode = mode
    server = http.server.HTTPServer(("127.0.0.1", 0), StubDecisionServer)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    out = tmp_path / "rows.jsonl"
    try:
        status = decision_probe.main(["--model", "m", "--port", str(server.server_port), "--shape", shape,
                                      "--repeats", str(repeats), "--warmup", "1", "--out", str(out)])
    finally:
        server.shutdown()
    return status, [json.loads(line) for line in out.read_text().splitlines()]


def test_correct_answers_are_graded_and_warmup_excluded(tmp_path, capsys):
    status, rows = probe(tmp_path, "correct")
    summary = json.loads(capsys.readouterr().out)
    assert status == 0
    assert len(rows) == 5 and rows[0]["warmup"]
    assert summary["requests"] == 4 and summary["failures"] == 0
    assert summary["accuracy"] == 1.0 and summary["graded_decisions"] == 12
    assert summary["output_tokens"] == 0


@pytest.mark.parametrize("mode, fragment", [("reject", "too long"), ("unnormalized", "probabilities sum")])
def test_rejections_and_malformed_answers_fail_the_run(tmp_path, capsys, mode, fragment):
    status, rows = probe(tmp_path, mode)
    summary = json.loads(capsys.readouterr().out)
    assert status == 1
    assert summary["failures"] == 4
    assert all(fragment in json.dumps(row["error"]) for row in rows)


def test_2k_shape_pads_state_and_keeps_ticket():
    body, labels = decision_probe.build_case("2k-1q", 3)
    assert len(body["state"]) > 4000
    assert decision_probe.TICKETS[3][0] in body["state"]
    assert labels == {"urgent": True}
