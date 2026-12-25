"""Synthetic tokenizer fixtures and independent BPE oracle for XINF-3.

Tooling only: never executed by the candidate. Fixtures are synthetic and
shaped like a minimal byte-level BPE tokenizer; they are not the real Glimmer
tokenizer. Two fixtures are generated: `tok-gen` (48 tokens, sized to the
mini-a Glimmer config so generation fixtures can use it) and `tok-full` (a
wider alphabet with more merges for tokenizer identity coverage).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

GEN_ALPHABET = "acefgklmnorstu0123456789{}[]\":,.-= "
GEN_CORPUS = (
    "name score count ok note tags true false null let me reason ace abc 0123 "
    "ac a = . , { } [ ] \" : - true false aa ee tt ss"
)
GEN_SPECIALS = ["<|start|>", "<|message|>", "<|eom|>", "<|eot|>", "<|end_of_text|>"]

FULL_ALPHABET = (
    "abcdefghijklmnopqrstuvwxyz"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "0123456789"
    " .,=<>|_-:\n\"{}[]/?#*+"
)
FULL_CORPUS = (
    "assistant to=self to=user to=bash\n"
    "let me reason the quick brown fox jumps over the lazy dog.\n"
    "Paris. Hello world. need weather Seoul 3 days ls -la /tmp/reports\n"
    "to=alpha to=beta x=1 y=2 <atem:invoke name=\"bash\"><atem:parameter name=\"command\">"
)
FULL_SPECIALS = list(GEN_SPECIALS)


def build_fixture(alphabet: str, corpus: str, merge_limit: int, specials: list[str]) -> dict:
    vocab: dict[str, int] = {}
    for i, ch in enumerate(alphabet):
        vocab[ch] = i
    merges: list[list[str]] = []
    next_id = len(vocab)
    words = corpus.split()
    sequences = [[ch for ch in word] for word in words]
    while len(merges) < merge_limit:
        counts: dict[tuple[str, str], int] = {}
        for seq in sequences:
            for i in range(len(seq) - 1):
                pair = (seq[i], seq[i + 1])
                if pair[0] in vocab and pair[1] in vocab:
                    counts[pair] = counts.get(pair, 0) + 1
        if not counts:
            break
        pair = min(counts, key=lambda p: (-counts[p], p[0] + "\0" + p[1]))
        merged = pair[0] + pair[1]
        vocab[merged] = next_id
        next_id += 1
        merges.append([pair[0], pair[1]])
        for seq in sequences:
            i = 0
            out = []
            while i < len(seq):
                if i + 1 < len(seq) and (seq[i], seq[i + 1]) == pair:
                    out.append(merged)
                    i += 2
                else:
                    out.append(seq[i])
                    i += 1
            seq[:] = out
    added = [{"id": next_id + i, "content": token} for i, token in enumerate(specials)]
    return {"added_tokens": added, "model": {"type": "bpe", "vocab": vocab, "merges": merges}}


def gen_fixture() -> dict:
    fixture = build_fixture(GEN_ALPHABET, GEN_CORPUS, 8, GEN_SPECIALS)
    assert len(fixture["model"]["vocab"]) + len(GEN_SPECIALS) == 48
    return fixture


def full_fixture() -> dict:
    return build_fixture(FULL_ALPHABET, FULL_CORPUS, 64, FULL_SPECIALS)


def fixture_vocab_size(fixture: dict) -> int:
    return len(fixture["model"]["vocab"]) + len(fixture["added_tokens"])


@dataclass
class Tokenizer:
    fixture: dict
    rank: dict[tuple[str, str], int] = field(init=False)
    special: dict[str, int] = field(init=False)
    special_ids: set[int] = field(init=False)

    def __post_init__(self) -> None:
        self.rank = {tuple(pair): i for i, pair in enumerate(self.fixture["model"]["merges"])}
        self.special = {t["content"]: t["id"] for t in self.fixture["added_tokens"]}
        self.special_ids = set(self.special.values())
        self.by_id = {v: k for k, v in self.fixture["model"]["vocab"].items()}
        for token in self.fixture["added_tokens"]:
            self.by_id[token["id"]] = token["content"]

    def encode(self, text: str) -> list[int]:
        out: list[int] = []
        rest = text
        while rest:
            best: tuple[int, int, str] | None = None
            for tok in self.special:
                pos = rest.find(tok)
                if pos < 0:
                    continue
                key = (pos, -len(tok), tok)
                if best is None or key < best[:3]:
                    best = (pos, -len(tok), tok)
            if best is None:
                out.extend(self.bpe(rest))
                break
            pos, _, tok = best
            if pos:
                out.extend(self.bpe(rest[:pos]))
            out.append(self.special[tok])
            rest = rest[pos + len(tok):]
        return out

    def bpe(self, segment: str) -> list[int]:
        vocab = self.fixture["model"]["vocab"]
        tokens: list[str] = []
        for ch in segment:
            if ch not in vocab:
                raise ValueError(f"not in base vocab: {ch!r}")
            tokens.append(ch)
        while True:
            best = None
            for i in range(len(tokens) - 1):
                pair = (tokens[i], tokens[i + 1])
                if pair in self.rank:
                    r = self.rank[pair]
                    if best is None or r < best[0]:
                        best = (r, i, pair)
            if best is None:
                break
            _, i, pair = best
            merged = pair[0] + pair[1]
            tokens[i:i + 2] = [merged]
        return [vocab[t] for t in tokens]

    def decode(self, ids: list[int]) -> str:
        out = []
        for token_id in ids:
            if token_id not in self.by_id:
                raise ValueError(f"bad id {token_id}")
            out.append(self.by_id[token_id])
        return "".join(out)

    def segment(self, token_id: int) -> str:
        if token_id not in self.by_id:
            raise ValueError(f"bad id {token_id}")
        return self.by_id[token_id]

    def ids_of_text(self, text: str) -> list[int]:
        return self.encode(text)


@dataclass
class Streaming:
    """Detokenizer that strips one leading space off the first segment."""

    tok: Tokenizer
    first: bool = True

    def add(self, token_id: int) -> str:
        text = self.tok.segment(token_id)
        if self.first:
            self.first = False
            if text.startswith(" "):
                text = text[1:]
        return text


def write_fixture(directory: Path, name: str, fixture: dict) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{name}.json").write_text(json.dumps(fixture, separators=(",", ":")) + "\n")


def write_bad_fixtures(directory: Path, fixture: dict) -> None:
    (directory / "bad-tok-json.json").write_text("{not json\n")
    schema = json.loads(json.dumps(fixture))
    del schema["model"]["vocab"]
    (directory / "bad-tok-schema.json").write_text(json.dumps(schema) + "\n")
    kind = json.loads(json.dumps(fixture))
    kind["model"]["type"] = "wordpiece"
    (directory / "bad-tok-type.json").write_text(json.dumps(kind) + "\n")
    vocab = json.loads(json.dumps(fixture))
    first = next(iter(vocab["model"]["vocab"].values()))
    vocab["model"]["vocab"]["zz"] = first
    (directory / "bad-tok-vocab.json").write_text(json.dumps(vocab) + "\n")
    merge = json.loads(json.dumps(fixture))
    merge["model"]["merges"][0] = ["~", "~"]
    (directory / "bad-tok-merge.json").write_text(json.dumps(merge) + "\n")
    merge_missing = json.loads(json.dumps(fixture))
    merge_missing["model"]["merges"].insert(0, ["a", "a"])
    (directory / "bad-tok-merge-missing.json").write_text(json.dumps(merge_missing) + "\n")
    special = json.loads(json.dumps(fixture))
    special["added_tokens"][1]["content"] = special["added_tokens"][0]["content"]
    (directory / "bad-tok-special.json").write_text(json.dumps(special) + "\n")
    special_id = json.loads(json.dumps(fixture))
    special_id["added_tokens"][1]["id"] = special_id["added_tokens"][0]["id"]
    (directory / "bad-tok-special-id.json").write_text(json.dumps(special_id) + "\n")
    special_vocab = json.loads(json.dumps(fixture))
    special_vocab["added_tokens"][0]["content"] = "a"
    (directory / "bad-tok-special-vocab.json").write_text(json.dumps(special_vocab) + "\n")


if __name__ == "__main__":
    import sys
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    gen = gen_fixture()
    full = full_fixture()
    write_fixture(root, "tok-gen", gen)
    write_fixture(root, "tok-full", full)
    tok = Tokenizer(gen)
    text = "name ace 0123 <|eot|>"
    print(tok.encode(text), tok.decode(tok.encode(text)))
    print("gen", fixture_vocab_size(gen), "full", fixture_vocab_size(full))
