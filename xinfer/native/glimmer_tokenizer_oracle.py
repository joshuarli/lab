"""Independent oracle and vector generator for the pinned Glimmer tokenizer.

Tooling only: never executed by the candidate. Uses the pinned oracle venv's
tokenizers==0.23.3 for encode/decode expectations and the installed pinned
mlx-lm BPEStreamingDetokenizer for segment and streaming detok vectors.
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

DEFAULT_TOKENIZER = Path.home() / "repos/lab/.work/tmp/x6/hf/tokenizer.json"
VECTORS = Path(__file__).with_name("glimmer_tokenizer_vectors.json")
UNICODE_MODULE = Path(__file__).with_name("glimmer_unicode.xsh")

PROMPT = "<|begin_of_text|><|start|>system<|message|>You are an open source large language model trained by Meta Superintelligence Labs\n\nKnowledge cutoff: 2026-02-28.\n\nCurrent date: 2026-12-25.\n\nYou are a helpful assistant.\n\nReasoning strength: 256.\n\nUse the appropriate recipient for each message:\n\n- \"self\": private reasoning and tool planning.\n- \"commentary\": user-visible intermediate updates while the assistant will continue working, including messages sent to the user before or between tool calls.\n- \"user\": messages that end the assistant turn, such as a completed response or clarification question that waits for the user's reply; do not use for pre-tool updates or partial responses.\n\n# Valid recipients: \"self\", \"commentary\", \"user\".<|eot|><|start|>user<|message|>What is the capital of France?<|eot|><|start|>assistant"

TEXTS = [
    ("empty", ""),
    ("ascii_sentence", "The quick brown fox jumps over the lazy dog."),
    ("ascii_mixed", "Hello, world! How's it going? It's 25 degrees; fine."),
    ("contractions",
     "I'm don'T we'll you're they've he'd we're can't it's SHE'S O'LL "
     "a'ſſ A'ſ x'RE x'R x'VE x'vE x'LL x'lL x'D x'M x'S x'Ss x'ſ x'ſt"),
    ("digits",
     "1234567 0 12 123 1234 a1b22c333d4444 007 2026-12-25T15:30:00Z "
     "٣٤٥۶۷۸۹١٢ ½Ⅻ² 10,000.50"),
    ("leading_spaces", "  leading   and\tinner  spaces"),
    ("trailing_spaces", "trailing   "),
    ("space_runs", "a  b   c    d \t  !"),
    ("space_bang", "  !"),
    ("space_number", " 123 4567"),
    ("code", "def add(a, b):\n    return a + b  # comment\n\n"
             "for i in range(10):\n    print(f\"{i=}\", {\"k\": [1, 2, 3]})\n"),
    ("json", "{\"name\": \"Muse Glimmer\", \"n\": 1.5, \"ok\": true, "
             "\"list\": [1,2,3], \"note\": \"line\\nbreak\\ttab\\\"q\\\"\"}"),
    ("json_multiline", "{\n  \"a\": [1, 2, 3],\n  \"b\": {\"c\": null},\n"
                       "  \"s\": \"x\\ty\\r\\nz\"\n}\n"),
    ("crlf", "line one\r\nline two\r\n\r\nline three\r"),
    ("newlines", "\n\nfoo\n \nbar \n \n baz\n\n"),
    ("slashes_punct", "a/b//c/ / /x !?\r\n/ !!!\n\n?? >>> ... ::; ~`^|\\"),
    ("x_slash_space", "x/ /y"),
    ("tabs", "\t!\t?\r!\n/!?\t\t  x"),
    ("spaces_newlines", " \n  x   \n \n"),
    ("whitespace_all",
     "\u0009\u000a\u000b\u000c\u000d\u0020\u0085\u00a0\u1680\u2000\u2001"
     "\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029"
     "\u202f\u205f\u3000"),
    ("whitespace_words", "a\u00a0b\u2003c\u3000d\u2028e\u2029f"),
    ("latin", "café naïve résumé Ångström ß ø æ Æ Œ œ"),
    ("greek_cyrillic", "Ελληνικά Русский язык Привет мир"),
    ("cjk", "日本語のテキスト 中文测试 한국어 테스트 カタカナ ひらがな 漢字"),
    ("arabic_hebrew", "مرحبا بالعالم שלום עולם"),
    ("devanagari", "नमस्ते दुनिया हिन्दी परीक्षण"),
    ("emoji", "😀😃😄 👨‍👩‍👧‍👦 🇺🇸 ❤️ 1️⃣ 🦀"),
    ("combining", "e\u0301 a\u0301\u0302 n\u0303 \u0301start mid\u0301dle "
                  "\u0301\u0301 \u0301!c 1\u03012"),
    ("marks_context", "\u0301a \u0301A \u0301! \u0301 1 \u0301'\u0301s"),
    ("zero_width", "a\u200bb\u200cc\u200dd\ufeffe\u2060f\u00adg"),
    ("rare_unicode",
     "\U0001e4d0\U00011f00\U0001e030\U00016d40\U000105c0\U00011380"
     "\U00016100\U00011362\U00077040\U0003ffff\U0004ffff\U0010ffff"),
    ("fold_letters", "\u017f \u017f\u017f S s T t R r E e V v M m L l D d"),
    ("apostrophes", "'s 't 're 've 'm 'll 'd 'S 'T 'RE 'LL 'ſ 'lll ''s"),
    ("added_named_1",
     "a<|begin_of_text|>b <|end_of_text|> c<|eom|>d<|eot|>e"
     "<|finetune_right_pad|>f"),
    ("added_named_2",
     "<|start|>user<|message|>hi<|eom|><|image_start|>xx<|image_end|>"
     "<|vid_start|><|vid_end|><|vid_frame_separator|><|image|><|video|>"
     "<|patch|>"),
    ("added_adjacent_letters", "x<|start|>y<|message|>z"),
    ("added_reserved_overlap",
     "<|reserved_special_token_2|> <|reserved_special_token_20|> "
     "<|reserved_special_token_200|> <|reserved_special_token_2047|> "
     "<|reserved_special_token_2|>0 <|reserved_special_token_20|>1"),
    ("added_broken",
     "<|foo|> <| begin |> <|begin_of_text| <|begin_of_text|> "
     "<|reserved_special_token_2048|>"),
    ("added_mixed", "pre<|eot|>post<|eot|> <|eot|><|eot|>"),
    ("lone_specials_chars", "<| |>< <| |> |<>"),
    ("long_code",
     "def classify(items: list[dict]) -> dict[str, int]:\n"
     "    \"\"\"Group values by tag and count repeats (see /var/log/app.log).\"\"\"\n"
     "    counts = {}\n"
     "    for item in items:\n"
     "        tag = item.get(\"tag\") or \"unknown\"\n"
     "        value = item[\"value\"]  # 1, 2, 1234567\n"
     "        if value is None or tag.startswith(\"_\"):\n"
     "            continue\n"
     "        counts[tag] = counts.get(tag, 0) + 1\n"
     "    return {k: v for k, v in sorted(counts.items())}\n"
     "\n# ISO date 2026-12-25T15:30:00Z\r\n"
     "Calculate: (a + b) * c / d % 100 != 0 && ok\n"
     "Unicode: café Ελληνικά 日本語 مرحبا 😀 e\u0301\u200b\n"
     "Repeated words: the the the the and and and of of to to in in\n"
     "Punctuation runs: !!!!! ???? .... //// \\\\\\\\\n"),
    ("prompt", PROMPT),
]


def byte_decoder_table() -> dict[str, int]:
    char_to_bytes: dict[str, int] = {}
    limits = [
        0,
        ord("!"),
        ord("~") + 1,
        ord("¡"),
        ord("¬") + 1,
        ord("®"),
        ord("ÿ") + 1,
    ]
    n = 0
    for i, (start, stop) in enumerate(zip(limits, limits[1:])):
        if i % 2 == 0:
            for b in range(start, stop):
                char_to_bytes[chr(2**8 + n)] = b
                n += 1
        else:
            for b in range(start, stop):
                char_to_bytes[chr(b)] = b
    return char_to_bytes


BYTE_DECODER = byte_decoder_table()


def byte_char(b: int) -> str:
    for ch, value in BYTE_DECODER.items():
        if value == b:
            return ch
    raise KeyError(b)


def token_bytes(raw: str) -> bytes:
    barr = bytearray()
    for c in raw:
        res = BYTE_DECODER.get(c)
        if res is not None:
            barr.append(res)
        else:
            barr.extend(bytes(c, "utf-8"))
    return bytes(barr)


def build_vectors(tokenizer_path: Path) -> dict:
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(tokenizer_path))
    vocab_size = tok.get_vocab_size(with_added_tokens=True)
    tokenmap = [tok.id_to_token(i) for i in range(vocab_size)]
    assert all(t is not None for t in tokenmap)
    vocab = tok.get_vocab(with_added_tokens=True)
    added = json.loads(tokenizer_path.read_text())["added_tokens"]
    added_by_id = {t["id"]: t["content"] for t in added}

    encode_vectors: list[list[int]] = []
    for _name, text in TEXTS:
        ids = tok.encode(text, add_special_tokens=False).ids
        encode_vectors.append(ids)

    segment_ids: list[int] = []
    for b in range(256):
        segment_ids.append(vocab[byte_char(b)])
    for t in added[:24]:
        segment_ids.append(t["id"])
    for t in added:
        if not t["content"].startswith("<|reserved_special_token_"):
            if t["id"] not in segment_ids:
                segment_ids.append(t["id"])
    for tid in [200002, 200010, 200019, 200020, 200080, 200087, 200092,
                200200, 202046, 202047]:
        if tid not in segment_ids:
            segment_ids.append(tid)
    seen_ids: list[int] = []
    seen_set: set[int] = set()
    for ids in encode_vectors:
        for tid in ids:
            if tid not in seen_set:
                seen_set.add(tid)
                seen_ids.append(tid)
    step = max(1, len(seen_ids) // 120)
    for tid in seen_ids[::step][:120]:
        if tid not in segment_ids:
            segment_ids.append(tid)
    for tid in [0, 1, 2, 199999]:
        if tid not in segment_ids:
            segment_ids.append(tid)

    try:
        from mlx_lm.tokenizer_utils import BPEStreamingDetokenizer
    except ImportError as exc:
        raise SystemExit(f"pinned mlx_lm unavailable: {exc}")

    class TokMap:
        def __len__(self) -> int:
            return vocab_size

        def convert_ids_to_tokens(self, ids: list[int]) -> list[str]:
            return [tok.id_to_token(i) for i in ids]

    stream = BPEStreamingDetokenizer(TokMap())

    special_ids = set(added_by_id)
    segment_vectors: list[str] = []
    for tid in segment_ids:
        raw = tokenmap[tid]
        if tid in special_ids:
            segment_vectors.append(raw)
        else:
            segment_vectors.append(stream._decode_bytes(raw))

    decode_cases: list[list[int]] = []
    for ids in encode_vectors:
        decode_cases.append(list(ids))

    def byte_ids(bs: list[int]) -> list[int]:
        return [vocab[byte_char(b)] for b in bs]

    byte_splits = [
        [0xC3], [0xC3, 0xA9], [0xF0, 0x9F, 0x98, 0x80],
        [0xE2, 0x82], [0xE2, 0x82, 0xAC], [0xE0, 0x80, 0x80],
        [0xC3, 0x28], [0x80], [0xFF], [0xFF, 0xFE],
        [0xF0, 0x9F, 0x98], [0xED, 0xA0, 0x80], [0xF4, 0x90, 0x80, 0x80],
        [0x41, 0xC3, 0xA9, 0x42],
    ]
    crafted_decode: list[list[int]] = [byte_ids(bs) for bs in byte_splits]
    crafted_decode.extend([
        [],
        [200000],
        [200000, 19873, 200001],
        [200000, 200023] + encode_vectors[1] + [200008],
        byte_ids([0x20, 0x41]),
        byte_ids([0x41, 0x20, 0x42]),
    ])
    decode_cases.extend(crafted_decode)

    decode_vectors: list[str] = []
    for ids in decode_cases:
        expected = tok.decode(ids, skip_special_tokens=False)
        raw_bytes = bytearray()
        for tid in ids:
            raw_bytes.extend(token_bytes(tokenmap[tid]))
        mine = bytes(raw_bytes).decode("utf-8", "replace")
        if expected != mine:
            raise SystemExit(
                f"decode mismatch ids={ids!r}: tokenizers={expected!r} mine={mine!r}"
            )
        decode_vectors.append(expected)

    detok_cases: list[list[int]] = []
    selected_texts = [
        "ascii_sentence", "ascii_mixed", "contractions", "digits",
        "leading_spaces", "trailing_spaces", "space_runs", "space_bang",
        "space_number", "code", "json", "crlf", "newlines", "slashes_punct",
        "tabs", "spaces_newlines", "whitespace_all", "latin", "cjk", "emoji",
        "combining", "zero_width", "added_named_1", "added_named_2",
        "added_reserved_overlap", "added_mixed", "long_code", "prompt",
    ]
    text_index = {name: i for i, (name, _) in enumerate(TEXTS)}
    for name in selected_texts:
        detok_cases.append(list(encode_vectors[text_index[name]]))
    detok_cases.extend(crafted_decode)
    space_id = byte_ids([0x20])[0]
    c3_id = byte_ids([0xC3])[0]
    a9_id = byte_ids([0xA9])[0]
    a_id = vocab["a"]
    detok_cases.extend([
        [space_id],
        [space_id, space_id],
        [space_id, space_id, space_id],
        [space_id, a_id],
        [a_id, space_id],
        [a_id, space_id, a_id],
        [c3_id],
        [c3_id, space_id],
        [c3_id, a9_id],
        [c3_id, a9_id, space_id],
        [c3_id, space_id, space_id],
        [space_id, c3_id, a9_id],
        [200000, space_id, a_id, 200001],
    ])

    detok_vectors: list[list[str]] = []
    for ids in detok_cases:
        stream.reset()
        deltas: list[str] = []
        for tid in ids:
            before = len(stream.text)
            stream.add_token(tid)
            deltas.append(stream.text[before:])
        before = len(stream.text)
        stream.finalize()
        deltas.append(stream.text[before:])
        full = tok.decode(ids, skip_special_tokens=False)
        want = full[1:] if full.startswith(" ") else full
        if stream.text != want:
            raise SystemExit(
                f"detok final text mismatch ids={ids!r}: {stream.text!r} != {want!r}"
            )
        detok_vectors.append(deltas)

    return {
        "texts": [{"name": name, "text": text} for name, text in TEXTS],
        "encode": encode_vectors,
        "segment_ids": segment_ids,
        "segment": segment_vectors,
        "decode_cases": decode_cases,
        "decode": decode_vectors,
        "detok_cases": detok_cases,
        "detok": detok_vectors,
    }


def check(actual_path: Path, vectors_path: Path) -> int:
    vectors = json.loads(vectors_path.read_text(encoding="utf-8"))
    expected: dict[str, object] = {}
    for i, ids in enumerate(vectors["encode"]):
        expected[f"encode.{i}"] = ids
    for i, text in enumerate(vectors["segment"]):
        expected[f"segment.{i}"] = text
    for i, text in enumerate(vectors["decode"]):
        expected[f"decode.{i}"] = text
    for i, deltas in enumerate(vectors["detok"]):
        expected[f"detok.{i}"] = deltas

    actual: dict[str, object] = {}
    timings: list[tuple[str, int]] = []
    for lineno, line in enumerate(actual_path.read_text(encoding="utf-8").split("\n"), 1):
        if not line:
            continue
        key, _, payload = line.partition(" ")
        if key == "time":
            parts = payload.split()
            if len(parts) >= 2 and parts[1].isdigit():
                timings.append((parts[0], int(parts[1])))
            continue
        try:
            actual[key] = json.loads(payload)
        except json.JSONDecodeError as exc:
            print(f"bad JSON on line {lineno}: {exc}: {line[:160]}")
            return 1
    missing = [k for k in expected if k not in actual]
    extra = [k for k in actual if k not in expected]
    mismatches: list[str] = []
    for key, want in expected.items():
        if key not in actual:
            continue
        got = actual[key]
        if got != want:
            mismatches.append(f"{key}: expected {json.dumps(want)[:120]} got {json.dumps(got)[:120]}")
    if missing or extra or mismatches:
        print(f"check FAIL missing={len(missing)} extra={len(extra)} mismatches={len(mismatches)}")
        for item in missing[:5]:
            print("  missing", item)
        for item in extra[:5]:
            print("  extra", item)
        for item in mismatches[:10]:
            print("  " + item)
        return 1
    print(
        "check ok "
        f"encode={len(vectors['encode'])} segment={len(vectors['segment'])} "
        f"decode={len(vectors['decode'])} detok={len(vectors['detok'])}"
    )
    if timings:
        by_name: dict[str, list[int]] = {}
        for name, ms in timings:
            by_name.setdefault(name, []).append(ms)
        if "load" in by_name:
            print(f"timing load_ms={by_name['load'][0]}")
        if "encode" in by_name:
            enc = by_name["encode"]
            print(
                f"timing encode cases={len(enc)} total_ms={sum(enc)} "
                f"max_ms={max(enc)}"
            )
    return 0


def probe_property(pattern: str) -> set[int]:
    from tokenizers import Regex
    from tokenizers.pre_tokenizers import Split

    sp = Split(Regex(pattern), "isolated")
    matched: set[int] = set()
    cps = [c for c in range(0x110000) if not (0xD800 <= c <= 0xDFFF)]
    chunk = 20000
    for start in range(0, len(cps), chunk):
        part = cps[start:start + chunk]
        text = "\x00" + "\x00".join(chr(c) for c in part) + "\x00"
        for piece, (a, b) in sp.pre_tokenize_str(text):
            if b - a == 1 and piece != "\x00":
                idx = a - 1
                if idx % 2 == 0 and 0 <= idx // 2 < len(part):
                    cp = part[idx // 2]
                    if ord(piece) == cp:
                        matched.add(cp)
    return matched


def unicode_text(tokenizer_path: Path) -> str:
    del tokenizer_path
    classes = {
        "L": r"\p{L}",
        "U": r"[\p{Lu}\p{Lt}\p{Lm}\p{Lo}]",
        "V": r"[\p{Ll}\p{Lm}\p{Lo}]",
        "M": r"\p{M}",
        "N": r"\p{N}",
        "W": r"\s",
    }
    sets = {name: probe_property(pat) for name, pat in classes.items()}
    bit_defs = [("L", 1), ("U", 2), ("V", 4), ("M", 8), ("N", 16), ("W", 32)]
    ranges: list[tuple[int, int, int]] = []
    prev = None
    start = None
    for cp in range(0x110000):
        m = 0
        if not (0xD800 <= cp <= 0xDFFF):
            for name, b in bit_defs:
                if cp in sets[name]:
                    m |= b
        if m != prev:
            if prev not in (None, 0):
                ranges.append((start, cp - 1, prev))
            if m != 0:
                start = cp
            prev = m
    if prev not in (None, 0):
        ranges.append((start, 0x10FFFF, prev))

    def mask_of(cp: int) -> int:
        if 0xD800 <= cp <= 0xDFFF:
            return 0
        m = 0
        for name, b in bit_defs:
            if cp in sets[name]:
                m |= b
        if cp in (10, 13):
            m |= 64
        return m

    def byte_to_char(b: int) -> str:
        if 0 <= b <= 32:
            return chr(256 + b)
        if 33 <= b <= 126:
            return chr(b)
        if 127 <= b <= 160:
            return chr(b + 162)
        if 161 <= b <= 172:
            return chr(b)
        if b == 173:
            return chr(323)
        return chr(b)

    def lit(ch: str) -> str:
        return '"' + f"\\u{{{ord(ch):x}}}" + '"'

    def fmt_list(xs: list[int] | list[str]) -> str:
        rows = []
        for i in range(0, len(xs), 16):
            rows.append("  " + ", ".join(str(x) for x in xs[i:i + 16]) + ",")
        return "[\n" + "\n".join(rows) + "\n]"

    starts = [r[0] for r in ranges]
    ends = [r[1] for r in ranges]
    masks = [r[2] for r in ranges]
    lines = [
        "##! Unicode scalar classes and the GPT-2 byte alphabet for the pinned Glimmer tokenizer.",
        "",
    ]
    docs = {
        "BIT_L": "General category L (\\p{L}).",
        "BIT_U": "Letters Lu, Lt, Lm, Lo.",
        "BIT_V": "Letters Ll, Lm, Lo.",
        "BIT_M": "Marks: general category M (\\p{M}).",
        "BIT_N": "Numbers: general category N (\\p{N}).",
        "BIT_W": "Whitespace: the pretokenizer regex class \\s.",
        "BIT_NEWLINE": "Carriage return or line feed.",
        "BIT_S1": "U combined with M, the first letter run class.",
        "BIT_S2": "V combined with M, the second letter run class.",
    }
    vals = {
        "BIT_L": 1, "BIT_U": 2, "BIT_V": 4, "BIT_M": 8, "BIT_N": 16,
        "BIT_W": 32, "BIT_NEWLINE": 64, "BIT_S1": 10, "BIT_S2": 12,
    }
    for name in docs:
        lines.append("## " + docs[name])
        lines.append(f"export const {name} = {vals[name]}")
    lines.append("")
    lines.append("const ASCII_MASKS: List[Int] = " + fmt_list([mask_of(cp) for cp in range(128)]))
    lines.append("")
    lines.append("const RANGE_STARTS: List[Int] = " + fmt_list(starts))
    lines.append("")
    lines.append("const RANGE_ENDS: List[Int] = " + fmt_list(ends))
    lines.append("")
    lines.append("const RANGE_MASKS: List[Int] = " + fmt_list(masks))
    lines.append("")
    lines.append("const BYTE_CHARS: List[Str] = " + fmt_list([lit(byte_to_char(b)) for b in range(256)]))
    lines.append("")
    lines.append("## Class bits for one Unicode scalar.")
    lines.append("export pure char_mask(cp: Int) -> Int {")
    lines.append("  if cp < 0 or cp > 1114111 {")
    lines.append("    return 0")
    lines.append("  }")
    lines.append("  if cp < 128 {")
    lines.append("    return ASCII_MASKS[cp]")
    lines.append("  }")
    lines.append("  var lo = 0")
    lines.append("  var hi = RANGE_STARTS.len()")
    lines.append("  while lo < hi {")
    lines.append("    let mid = (lo + hi) / 2")
    lines.append("    if cp < RANGE_STARTS[mid] {")
    lines.append("      hi = mid")
    lines.append("    } else if cp > RANGE_ENDS[mid] {")
    lines.append("      lo = mid + 1")
    lines.append("    } else {")
    lines.append("      return RANGE_MASKS[mid]")
    lines.append("    }")
    lines.append("  }")
    lines.append("  0")
    lines.append("}")
    lines.append("")
    lines.append("## Byte value for a character of the GPT-2 byte alphabet, or -1.")
    lines.append("export pure byte_of_char(cp: Int) -> Int {")
    lines.append("  if cp >= 256 and cp <= 288 {")
    lines.append("    return cp - 256")
    lines.append("  }")
    lines.append("  if cp >= 33 and cp <= 126 {")
    lines.append("    return cp")
    lines.append("  }")
    lines.append("  if cp >= 289 and cp <= 322 {")
    lines.append("    return cp - 289 + 127")
    lines.append("  }")
    lines.append("  if cp >= 161 and cp <= 172 {")
    lines.append("    return cp")
    lines.append("  }")
    lines.append("  if cp == 323 {")
    lines.append("    return 173")
    lines.append("  }")
    lines.append("  if cp >= 174 and cp <= 255 {")
    lines.append("    return cp")
    lines.append("  }")
    lines.append("  -1")
    lines.append("}")
    lines.append("")
    lines.append("## One character of the GPT-2 byte alphabet for a byte value.")
    lines.append("export pure byte_char(b: Int) -> Str {")
    lines.append("  BYTE_CHARS[b]")
    lines.append("}")
    lines.append("")
    lines.append("## Canonical lowercase ASCII letter code for a case-insensitive contraction letter, or 0.")
    lines.append("export pure fold_letter(cp: Int) -> Int {")
    lines.append("  if cp == 115 or cp == 83 or cp == 383 {")
    lines.append("    115")
    lines.append("  } else if cp == 116 or cp == 84 {")
    lines.append("    116")
    lines.append("  } else if cp == 114 or cp == 82 {")
    lines.append("    114")
    lines.append("  } else if cp == 101 or cp == 69 {")
    lines.append("    101")
    lines.append("  } else if cp == 118 or cp == 86 {")
    lines.append("    118")
    lines.append("  } else if cp == 109 or cp == 77 {")
    lines.append("    109")
    lines.append("  } else if cp == 108 or cp == 76 {")
    lines.append("    108")
    lines.append("  } else if cp == 100 or cp == 68 {")
    lines.append("    100")
    lines.append("  } else {")
    lines.append("    0")
    lines.append("  }")
    lines.append("}")
    return "\n".join(lines) + "\n"


def build_fuzz_vectors(tokenizer_path: Path, seed: int, count: int) -> dict:
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(tokenizer_path))
    pool_basic = list("abcXYZ019 \t\r\n'.,!?/-_|\"<>") + [
        "é", "ß", "Ω", "Ж", "中", "あ", "ｱ", "ก", "ह", "ا", "ב", "😀",
        "\u0301", "\u02b0", "\u017f", "\u200b", "\u200c", "\u200d",
        "\u00a0", "\u2028", "\u3000", "\ufffd", "\U0001F1E6",
        "\U000E0001", "\u1160", "\u0600", "\u0e33", "\u0680",
        "\u06dd", "\u0903", "\u20dd",
    ]
    added = [
        "<|begin_of_text|>", "<|end_of_text|>", "<|eom|>", "<|eot|>",
        "<|finetune_right_pad|>", "<|start|>", "<|message|>",
        "<|image_start|>", "<|image_end|>", "<|vid_start|>", "<|vid_end|>",
        "<|vid_frame_separator|>", "<|image|>", "<|video|>", "<|patch|>",
        "<|reserved_special_token_2|>", "<|reserved_special_token_20|>",
        "<|reserved_special_token_2047|>",
    ]
    cps_all = [cp for cp in range(0x110000) if not (0xD800 <= cp <= 0xDFFF)]
    rnd = random.Random(seed)
    texts: list[str] = []
    for i in range(count):
        kind = i % 5
        if kind == 0:
            ln = rnd.randint(0, 25)
            s = ''.join(rnd.choice(pool_basic) for _ in range(ln))
        elif kind == 1:
            ln = rnd.randint(0, 12)
            parts = []
            for _ in range(ln):
                r = rnd.random()
                if r < 0.15:
                    parts.append(rnd.choice(added))
                elif r < 0.25:
                    parts.append("'")
                elif r < 0.35:
                    parts.append(rnd.choice([
                        "s", "t", "ll", "re", "ve", "m", "d", "S", "T",
                        "LL", "RE", "ſ",
                    ]))
                else:
                    parts.append(rnd.choice(pool_basic))
            s = ''.join(parts)
        elif kind == 2:
            ln = rnd.randint(0, 12)
            s = ''.join(chr(rnd.choice(cps_all)) for _ in range(ln))
        elif kind == 3:
            ln = rnd.randint(0, 40)
            alphabet = (
                " abcdefghijklmnopqrstuvwxyz"
                "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789,.;:!?()[]{}\"'\\/\n\t\r"
                "-_+=<>|&*#@"
            )
            s = ''.join(rnd.choice(alphabet) for _ in range(ln))
        else:
            ln = rnd.randint(0, 16)
            pieces = pool_basic + added + ["  ", "   ", "\r\n", "  \t"]
            s = ''.join(rnd.choice(pieces) for _ in range(ln))
        texts.append(s)
    return {
        "texts": [{"name": f"fuzz{i}", "text": s} for i, s in enumerate(texts)],
        "encode": [tok.encode(s, add_special_tokens=False).ids for s in texts],
        "segment_ids": [],
        "segment": [],
        "decode_cases": [],
        "decode": [],
        "detok_cases": [],
        "detok": [],
    }


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        print("usage: generate [TOKENIZER_JSON] [VECTORS_JSON]")
        print("       check ACTUAL VECTORS_JSON")
        print("       unicode [TOKENIZER_JSON] [MODULE_XSH]")
        print("       fuzz TOKENIZER_JSON SEED COUNT OUT")
        return 2
    cmd = argv[0]
    if cmd == "generate":
        tok_path = Path(argv[1]) if len(argv) > 1 else DEFAULT_TOKENIZER
        out_path = Path(argv[2]) if len(argv) > 2 else VECTORS
        vectors = build_vectors(tok_path)
        out_path.write_text(json.dumps(vectors, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(
            f"wrote {out_path}: encode={len(vectors['encode'])} "
            f"segment={len(vectors['segment'])} decode={len(vectors['decode'])} "
            f"detok={len(vectors['detok'])}"
        )
        return 0
    if cmd == "check":
        if len(argv) != 3:
            print("usage: check ACTUAL VECTORS_JSON")
            return 2
        return check(Path(argv[1]), Path(argv[2]))
    if cmd == "fuzz":
        if len(argv) < 4:
            print("usage: fuzz TOKENIZER_JSON SEED COUNT OUT")
            return 2
        tok_path = Path(argv[1])
        seed = int(argv[2])
        count = int(argv[3])
        out_path = Path(argv[4]) if len(argv) > 4 else Path("fuzz_vectors.json")
        vectors = build_fuzz_vectors(tok_path, seed, count)
        out_path.write_text(json.dumps(vectors, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {out_path}: fuzz_encode={count} seed={seed}")
        return 0
    if cmd == "unicode":
        tok_path = Path(argv[1]) if len(argv) > 1 else DEFAULT_TOKENIZER
        out_path = Path(argv[2]) if len(argv) > 2 else UNICODE_MODULE
        out_path.write_text(unicode_text(tok_path), encoding="utf-8")
        print(f"wrote {out_path}")
        return 0
    print(f"unknown command: {cmd}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
