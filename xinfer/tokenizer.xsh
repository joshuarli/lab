##! Byte-level BPE tokenizer policy for synthetic fixtures and the pinned Glimmer tokenizer.

## A parsed BPE tokenizer fixture or the pinned Glimmer tokenizer.
export type Tokenizer = {
  vocab: Map[Str, Int],
  by_id: Map[Int, Str],
  ranks: Map[Str, Int],
  specials: Map[Str, Int],
  special_ids: Set[Int],
  real: Bool = false,
  ignore_merges: Bool = false,
}

type AddedToken = {id: Int, content: Str}
type TokenizerModel = {type: Str, vocab: Map[Str, Int], merges: List[List[Str]]}
type TokenizerFile = {added_tokens: List[AddedToken], model: TokenizerModel}

type RealModel = {
  type: Str,
  vocab: Map[Str, Int],
  merges: List[List[Str]],
  ignore_merges: Bool,
}
type RealTokenizerFile = {added_tokens: List[AddedToken], model: RealModel}

## Streaming detokenizer state; strips one leading space off the first segment.
export type Detok = {first: Bool, unflushed: Str = "", emitted: Bool = false}

## One detokenizer step: the next state and the delta text.
export type DetokDelta = {detok: Detok, text: Str}

## Parse and validate a synthetic BPE tokenizer fixture.
export proc parse_tokenizer(text: Str) -> Result[Tokenizer, Error] {
  let raw = match json.decode(text) {
    Err(_) => {
      return Err(error.failure("tokenizer-json"))
    },
    Ok(value) => value
  }
  let file = match raw.require(TokenizerFile) {
    Err(_) => {
      return Err(error.failure("tokenizer-schema"))
    },
    Ok(value) => value
  }
  if file.model.type != "bpe" {
    return Err(error.failure("tokenizer-type"))
  }
  var by_id: Map[Int, Str] = map.empty()
  for token in file.model.vocab.keys() {
    let id = file.model.vocab.get(token)?
    if id < 0 or token == "" {
      return Err(error.failure("tokenizer-vocab"))
    }
    if let Ok(_) = by_id.get(id) {
      return Err(error.failure("tokenizer-vocab"))
    }
    by_id = by_id.set(id, token)
  }
  var ranks: Map[Str, Int] = map.empty()
  var rank_index = 0
  for pair in file.model.merges {
    if pair.len() != 2 {
      return Err(error.failure("tokenizer-merge"))
    }
    let left = pair.get(0)?
    let right = pair.get(1)?
    if !(left in file.model.vocab) or !(right in file.model.vocab) {
      return Err(error.failure("tokenizer-merge"))
    }
    if !((left + right) in file.model.vocab) {
      return Err(error.failure("tokenizer-merge"))
    }
    let key = left + "\u{0}" + right
    if let Ok(_) = ranks.get(key) {
      return Err(error.failure("tokenizer-merge"))
    }
    ranks = ranks.set(key, rank_index)
    rank_index += 1
  }
  var specials: Map[Str, Int] = map.empty()
  var special_ids: Set[Int] = set.empty()
  for token in file.added_tokens {
    if token.content == "" or token.id < 0 {
      return Err(error.failure("tokenizer-special"))
    }
    if token.content in file.model.vocab {
      return Err(error.failure("tokenizer-special"))
    }
    if let Ok(_) = by_id.get(token.id) {
      return Err(error.failure("tokenizer-special"))
    }
    if let Ok(_) = specials.get(token.content) {
      return Err(error.failure("tokenizer-special"))
    }
    by_id = by_id.set(token.id, token.content)
    specials = specials.set(token.content, token.id)
    special_ids = special_ids.add(token.id)
  }
  Ok(Tokenizer(vocab: file.model.vocab, by_id: by_id, ranks: ranks,
               specials: specials, special_ids: special_ids))
}

## Parse and validate the pinned Glimmer tokenizer JSON.
export proc parse_glimmer_tokenizer(text: Str) -> Result[Tokenizer, Error] {
  let raw = match json.decode(text) {
    Err(_) => {
      return Err(error.failure("tokenizer-json"))
    },
    Ok(value) => value
  }
  let file = match raw.require(RealTokenizerFile) {
    Err(_) => {
      return Err(error.failure("tokenizer-schema"))
    },
    Ok(value) => value
  }
  if file.model.type != "BPE" {
    return Err(error.failure("tokenizer-type"))
  }
  if file.model.vocab.len() == 0 or file.model.merges.len() == 0 {
    return Err(error.failure("tokenizer-vocab"))
  }
  let vocab = file.model.vocab
  var by_id: Map[Int, Str] = map.empty()
  for entry in vocab {
    if entry.value < 0 or entry.key == "" {
      return Err(error.failure("tokenizer-vocab"))
    }
    by_id = by_id.set(entry.value, entry.key)
  }
  if by_id.len() != vocab.len() {
    return Err(error.failure("tokenizer-vocab"))
  }
  var ranks: Map[Str, Int] = map.empty()
  var rank_index = 0
  for pair in file.model.merges {
    if pair.len() != 2 {
      return Err(error.failure("tokenizer-merge"))
    }
    let left = pair.get(0)?
    let right = pair.get(1)?
    ranks = ranks.set(left + "\u{0}" + right, rank_index)
    rank_index += 1
  }
  if ranks.len() != file.model.merges.len() {
    return Err(error.failure("tokenizer-merge"))
  }
  var specials: Map[Str, Int] = map.empty()
  var special_ids: Set[Int] = set.empty()
  for token in file.added_tokens {
    if token.id < 0 or token.content.byte_len() < 4 {
      return Err(error.failure("tokenizer-special"))
    }
    if token.content in vocab {
      return Err(error.failure("tokenizer-special"))
    }
    if let Ok(_) = specials.get(token.content) {
      return Err(error.failure("tokenizer-special"))
    }
    if let Ok(_) = by_id.get(token.id) {
      return Err(error.failure("tokenizer-special"))
    }
    if !token.content.starts_with("<|") or !token.content.ends_with("|>") {
      return Err(error.failure("tokenizer-special"))
    }
    let inner = token.content.byte_slice(2, token.content.byte_len() - 4)
    if "|>" in inner {
      return Err(error.failure("tokenizer-special"))
    }
    by_id = by_id.set(token.id, token.content)
    specials = specials.set(token.content, token.id)
    special_ids = special_ids.add(token.id)
  }
  Ok(Tokenizer(vocab: vocab, by_id: by_id, ranks: ranks, specials: specials,
               special_ids: special_ids, real: true,
               ignore_merges: file.model.ignore_merges))
}

## Total token count of a tokenizer fixture.
export proc vocab_size(tok: Tokenizer) -> Int {
  tok.by_id.len()
}

## True when the id is an added special token.
export proc is_special(tok: Tokenizer, id: Int) -> Bool {
  id in tok.special_ids
}

## Segment text for one token id.
export proc segment(tok: Tokenizer, id: Int) -> Result[Str, Error] {
  match tok.by_id.get(id) {
    Err(_) => Err(error.failure("tokenizer-id")),
    Ok(text) => {
      if tok.real {
        if id in tok.special_ids {
          Ok(text)
        } else {
          glimmer_mlx_lossy(text)
        }
      } else {
        Ok(text)
      }
    }
  }
}

pure rank_of(tok: Tokenizer, left: Str, right: Str) -> Int? {
  match tok.ranks.get(left + "\u{0}" + right) {
    Err(_) => null,
    Ok(rank) => rank
  }
}

proc bpe(tok: Tokenizer, segment_text: Str) -> Result[List[Int], Error] {
  var tokens: List[Str] = []
  for ch in segment_text {
    if !(ch in tok.vocab) {
      return Err(error.failure("tokenizer-char"))
    }
    tokens += [ch]
  }
  while tokens.len() > 1 {
    var best_rank = -1
    var best_i = -1
    var best_left = ""
    var best_right = ""
    for i in range(tokens.len() - 1) {
      let left = tokens.get(i)?
      let right = tokens.get(i + 1)?
      if let rank = rank_of(tok, left, right) {
        if best_rank < 0 or rank < best_rank {
          best_rank = rank
          best_i = i
          best_left = left
          best_right = right
        }
      }
    }
    if best_i < 0 {
      break
    }
    var merged: List[Str] = []
    var i = 0
    while i < tokens.len() {
      let left = tokens.get(i)?
      if i + 1 < tokens.len() {
        let right = tokens.get(i + 1)?
        if left == best_left and right == best_right {
          merged += [left + right]
          i += 2
        } else {
          merged += [left]
          i += 1
        }
      } else {
        merged += [left]
        i += 1
      }
    }
    tokens = merged
  }
  var ids: List[Int] = []
  for token in tokens {
    ids += [tok.vocab.get(token)?]
  }
  Ok(ids)
}

pure glimmer_bpe(tok: Tokenizer, word: Str) -> Result[List[Int], Error] {
  if tok.ignore_merges {
    if let Ok(id) = tok.vocab.get(word) {
      return Ok([id])
    }
  }
  var tokens: List[Str] = []
  for ch in word {
    match tok.vocab.get(ch) {
      Err(_) => return Err(error.failure("tokenizer-char")),
      Ok(_) => tokens += [ch]
    }
  }
  while tokens.len() > 1 {
    var best_rank = -1
    var best_i = -1
    var best_left = ""
    var best_right = ""
    for i in range(tokens.len() - 1) {
      let left = tokens.get(i)?
      let right = tokens.get(i + 1)?
      if let rank = rank_of(tok, left, right) {
        if best_rank < 0 or rank < best_rank {
          best_rank = rank
          best_i = i
          best_left = left
          best_right = right
        }
      }
    }
    if best_i < 0 {
      break
    }
    var merged: List[Str] = []
    var i = 0
    while i < tokens.len() {
      let left = tokens.get(i)?
      if i + 1 < tokens.len() {
        let right = tokens.get(i + 1)?
        if left == best_left and right == best_right {
          merged += [left + right]
          i += 2
        } else {
          merged += [left]
          i += 1
        }
      } else {
        merged += [left]
        i += 1
      }
    }
    tokens = merged
  }
  var ids: List[Int] = []
  for token in tokens {
    ids += [tok.vocab.get(token)?]
  }
  Ok(ids)
}

pure glimmer_contraction_len(cps: List[Int], at: Int) -> Int {
  let n = cps.len()
  if at >= n or cps[at] != 39 {
    return 0
  }
  if at + 1 >= n {
    return 0
  }
  let c1 = uni_fold_letter(cps[at + 1])
  if c1 == 115 or c1 == 116 or c1 == 109 or c1 == 100 {
    return 2
  }
  if c1 == 114 or c1 == 118 {
    if at + 2 < n and uni_fold_letter(cps[at + 2]) == 101 {
      return 3
    }
    return 0
  }
  if c1 == 108 {
    if at + 2 < n and uni_fold_letter(cps[at + 2]) == 108 {
      return 3
    }
    return 0
  }
  0
}

pure glimmer_match_a(cps: List[Int], masks: List[Int], start: Int, n: Int) -> Int {
  if start >= n {
    return -1
  }
  var k = start
  while k < n and masks[k].bit_and(UNI_BIT_S1) != 0 {
    k += 1
  }
  var t = k
  if t >= n {
    t = n - 1
  }
  while t >= start and masks[t].bit_and(UNI_BIT_S2) == 0 {
    t -= 1
  }
  if t < start {
    return -1
  }
  var e = t
  while e < n and masks[e].bit_and(UNI_BIT_S2) != 0 {
    e += 1
  }
  e + glimmer_contraction_len(cps, e)
}

pure glimmer_match_b(cps: List[Int], masks: List[Int], start: Int, n: Int) -> Int {
  if start >= n or masks[start].bit_and(UNI_BIT_S1) == 0 {
    return -1
  }
  var e = start
  while e < n and masks[e].bit_and(UNI_BIT_S1) != 0 {
    e += 1
  }
  while e < n and masks[e].bit_and(UNI_BIT_S2) != 0 {
    e += 1
  }
  e + glimmer_contraction_len(cps, e)
}

pure glimmer_match(cps: List[Int], masks: List[Int], pos: Int) -> Int {
  let n = cps.len()
  let m0 = masks[pos]
  let prefix_ok = m0.bit_and(UNI_BIT_L + UNI_BIT_N + UNI_BIT_NEWLINE) == 0
  if prefix_ok {
    let ea = glimmer_match_a(cps, masks, pos + 1, n)
    if ea >= 0 {
      return ea
    }
  }
  let ea0 = glimmer_match_a(cps, masks, pos, n)
  if ea0 >= 0 {
    return ea0
  }
  if prefix_ok {
    let eb = glimmer_match_b(cps, masks, pos + 1, n)
    if eb >= 0 {
      return eb
    }
  }
  let eb0 = glimmer_match_b(cps, masks, pos, n)
  if eb0 >= 0 {
    return eb0
  }
  if m0.bit_and(UNI_BIT_N) != 0 {
    var e = pos + 1
    if e < n and masks[e].bit_and(UNI_BIT_N) != 0 {
      e += 1
    }
    if e < n and masks[e].bit_and(UNI_BIT_N) != 0 {
      e += 1
    }
    return e
  }
  let punct_bits = UNI_BIT_W + UNI_BIT_L + UNI_BIT_N
  var j = pos
  if cps[pos] == 32 {
    j = pos + 1
  }
  if j < n and masks[j].bit_and(punct_bits) == 0 {
    var e = j
    while e < n and masks[e].bit_and(punct_bits) == 0 {
      e += 1
    }
    while e < n and (cps[e] == 10 or cps[e] == 13 or cps[e] == 47) {
      e += 1
    }
    return e
  }
  if m0.bit_and(UNI_BIT_W) != 0 {
    var k = pos
    while k < n and masks[k].bit_and(UNI_BIT_W) != 0 {
      k += 1
    }
    var t = k - 1
    while t >= pos and !(cps[t] == 10 or cps[t] == 13) {
      t -= 1
    }
    if t >= pos {
      var e = t
      while e < k and (cps[e] == 10 or cps[e] == 13) {
        e += 1
      }
      return e
    }
    if k == n {
      return k
    }
    if k - pos >= 2 {
      return k - 1
    }
    return k
  }
  pos + 1
}

pure glimmer_bytelevel(cps: List[Int], start: Int, end: Int) -> Str {
  var parts: List[Str] = []
  for i in range(start, end) {
    let cp = cps[i]
    if cp < 128 {
      parts += [uni_byte_char(cp)]
    } else if cp < 2048 {
      parts += [uni_byte_char(192 + cp / 64), uni_byte_char(128 + cp % 64)]
    } else if cp < 65536 {
      parts += [uni_byte_char(224 + cp / 4096),
                uni_byte_char(128 + (cp / 64) % 64),
                uni_byte_char(128 + cp % 64)]
    } else {
      parts += [uni_byte_char(240 + cp / 262144),
                uni_byte_char(128 + (cp / 4096) % 64),
                uni_byte_char(128 + (cp / 64) % 64),
                uni_byte_char(128 + cp % 64)]
    }
  }
  parts.join("")
}

pure glimmer_encode_chunk(tok: Tokenizer, chunk: Str) -> Result[List[Int], Error] {
  let cps = [ch.ord() ?? 0 for ch in chunk]
  let masks = [uni_char_mask(cp) for cp in cps]
  var out: List[Int] = []
  var pos = 0
  let n = cps.len()
  while pos < n {
    let end = glimmer_match(cps, masks, pos)
    let word = glimmer_bytelevel(cps, pos, end)
    let ids = glimmer_bpe(tok, word)?
    out += ids
    pos = end
  }
  Ok(out)
}

proc glimmer_encode(tok: Tokenizer, text: Str) -> Result[List[Int], Error] {
  var out: List[Int] = []
  var pos = 0
  let total = text.byte_len()
  while pos < total {
    var search = pos
    var found_pos = -1
    var found_len = 0
    var found_id = 0
    var done = false
    while !done {
      if let p = text.find("<|", search) {
        if let c = text.find("|>", p + 2) {
          let cand_len = c + 2 - p
          let cand = text.byte_slice(p, cand_len)
          if let Ok(id) = tok.specials.get(cand) {
            found_pos = p
            found_len = cand_len
            found_id = id
            done = true
          } else {
            search = p + 1
          }
        } else {
          done = true
        }
      } else {
        done = true
      }
    }
    if found_pos < 0 {
      let ids = glimmer_encode_chunk(tok, text.byte_slice(pos, total - pos))?
      out += ids
      break
    }
    if found_pos > pos {
      let ids = glimmer_encode_chunk(tok, text.byte_slice(pos, found_pos - pos))?
      out += ids
    }
    out += [found_id]
    pos = found_pos + found_len
  }
  Ok(out)
}

## Encode text into token ids; recognizes added special tokens before BPE.
export proc encode(tok: Tokenizer, text: Str) -> Result[List[Int], Error] {
  if tok.real {
    return glimmer_encode(tok, text)
  }
  var out: List[Int] = []
  var rest = text
  while rest.count_chars() > 0 {
    var best_pos = -1
    var best_len = 0
    var best_text = ""
    for special in tok.specials.keys() {
      if let idx = rest.find(special) {
        let len = special.count_chars()
        if best_pos < 0 or idx < best_pos or (idx == best_pos and len > best_len) {
          best_pos = idx
          best_len = len
          best_text = special
        }
      }
    }
    if best_pos < 0 {
      let ids = bpe(tok, rest)?
      for id in ids {
        out += [id]
      }
      rest = ""
    } else {
      if best_pos > 0 {
        let ids = bpe(tok, rest.byte_slice(0, best_pos))?
        for id in ids {
          out += [id]
        }
      }
      out += [tok.specials.get(best_text)?]
      rest = rest.byte_slice(best_pos + best_text.byte_len())
    }
  }
  Ok(out)
}

pure glimmer_token_bytes(raw: Str) -> List[Int] {
  var out: List[Int] = []
  for ch in raw {
    let cp = ch.ord() ?? -1
    let b = uni_byte_of_char(cp)
    if b >= 0 {
      out += [b]
    } else if cp < 128 {
      out += [cp]
    } else if cp < 2048 {
      out += [192 + cp / 64, 128 + cp % 64]
    } else if cp < 65536 {
      out += [224 + cp / 4096, 128 + (cp / 64) % 64, 128 + cp % 64]
    } else {
      out += [240 + cp / 262144, 128 + (cp / 4096) % 64,
              128 + (cp / 64) % 64, 128 + cp % 64]
    }
  }
  out
}

pure glimmer_mlx_token_bytes(raw: Str) -> List[Int] {
  var out: List[Int] = []
  for ch in raw {
    let cp = ch.ord() ?? -1
    let b = uni_byte_of_char(cp)
    if b > 0 {
      out += [b]
    } else if cp < 128 {
      out += [cp]
    } else if cp < 2048 {
      out += [192 + cp / 64, 128 + cp % 64]
    } else if cp < 65536 {
      out += [224 + cp / 4096, 128 + (cp / 64) % 64, 128 + cp % 64]
    } else {
      out += [240 + cp / 262144, 128 + (cp / 4096) % 64,
              128 + (cp / 64) % 64, 128 + cp % 64]
    }
  }
  out
}

pure glimmer_mlx_lossy(raw: Str) -> Result[Str, Error] {
  let data = bytes.from_ints(glimmer_mlx_token_bytes(raw))?
  Ok(data.decode_lossy())
}

## Decode token ids back to text.
export proc decode(tok: Tokenizer, ids: List[Int]) -> Result[Str, Error] {
  if tok.real {
    var out: List[Int] = []
    for id in ids {
      let raw = match tok.by_id.get(id) {
        Err(_) => {
          return Err(error.failure("tokenizer-id"))
        },
        Ok(text) => text
      }
      out += glimmer_token_bytes(raw)
    }
    let data = bytes.from_ints(out)?
    return Ok(data.decode_lossy())
  }
  var out = ""
  for id in ids {
    out += segment(tok, id)?
  }
  Ok(out)
}

proc glimmer_detok_add(tok: Tokenizer, detok: Detok, id: Int) -> Result[DetokDelta, Error] {
  let raw = match tok.by_id.get(id) {
    Err(_) => {
      return Err(error.failure("tokenizer-id"))
    },
    Ok(text) => text
  }
  let unflushed = detok.unflushed + raw
  let text = glimmer_mlx_lossy(unflushed)?
  let is_space_token = raw.count_chars() == 1
    and uni_byte_of_char(raw.ord() ?? -1) == 32
  if !text.ends_with("\u{fffd}") and !is_space_token {
    var out = text
    if !detok.emitted and out.starts_with(" ") {
      out = out.byte_slice(1)
    }
    let emitted = detok.emitted or out.byte_len() > 0
    return Ok(DetokDelta(
      detok: Detok(first: false, unflushed: "", emitted: emitted), text: out))
  }
  Ok(DetokDelta(
    detok: Detok(first: false, unflushed: unflushed, emitted: detok.emitted), text: ""))
}

proc glimmer_detok_finalize(detok: Detok) -> Result[DetokDelta, Error] {
  let text = glimmer_mlx_lossy(detok.unflushed)?
  var out = text
  if !detok.emitted and out.starts_with(" ") {
    out = out.byte_slice(1)
  }
  let emitted = detok.emitted or out.byte_len() > 0
  Ok(DetokDelta(
    detok: Detok(first: false, unflushed: "", emitted: emitted), text: out))
}

## Streaming detokenizer: one token id, returning the next state and delta.
export proc detok_add(tok: Tokenizer, detok: Detok, id: Int) -> Result[DetokDelta, Error] {
  if tok.real {
    return glimmer_detok_add(tok, detok, id)
  }
  var text = segment(tok, id)?
  var first = detok.first
  if first {
    first = false
    if text.starts_with(" ") {
      text = text.byte_slice(1)
    }
  }
  Ok(DetokDelta(detok: Detok(first: first), text: text))
}

## Flush any held streaming detokenizer text at end of generation.
export proc detok_finalize(tok: Tokenizer, detok: Detok) -> Result[DetokDelta, Error] {
  if tok.real {
    return glimmer_detok_finalize(detok)
  }
  Ok(DetokDelta(detok: detok, text: ""))
}

const UNI_BIT_L = 1
const UNI_BIT_U = 2
const UNI_BIT_V = 4
const UNI_BIT_M = 8
const UNI_BIT_N = 16
const UNI_BIT_W = 32
const UNI_BIT_NEWLINE = 64
const UNI_BIT_S1 = 10
const UNI_BIT_S2 = 12

const UNI_ASCII_MASKS: List[Int] = [
  0, 0, 0, 0, 0, 0, 0, 0, 0, 32, 96, 32, 32, 96, 0, 0,
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
  32, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
  16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 0, 0, 0, 0, 0, 0,
  0, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3,
  3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 0, 0, 0, 0, 0,
  0, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5,
  5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 0, 0, 0, 0, 0,
]

const UNI_RANGE_STARTS: List[Int] = [
  9, 32, 48, 65, 97, 133, 160, 170, 178, 181, 185, 186, 188, 192, 216, 223,
  248, 256, 257, 258, 259, 260, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270,
  271, 272, 273, 274, 275, 276, 277, 278, 279, 280, 281, 282, 283, 284, 285, 286,
  287, 288, 289, 290, 291, 292, 293, 294, 295, 296, 297, 298, 299, 300, 301, 302,
  303, 304, 305, 306, 307, 308, 309, 310, 311, 313, 314, 315, 316, 317, 318, 319,
  320, 321, 322, 323, 324, 325, 326, 327, 328, 330, 331, 332, 333, 334, 335, 336,
  337, 338, 339, 340, 341, 342, 343, 344, 345, 346, 347, 348, 349, 350, 351, 352,
  353, 354, 355, 356, 357, 358, 359, 360, 361, 362, 363, 364, 365, 366, 367, 368,
  369, 370, 371, 372, 373, 374, 375, 376, 378, 379, 380, 381, 382, 385, 387, 388,
  389, 390, 392, 393, 396, 398, 402, 403, 405, 406, 409, 412, 414, 415, 417, 418,
  419, 420, 421, 422, 424, 425, 426, 428, 429, 430, 432, 433, 436, 437, 438, 439,
  441, 443, 444, 445, 448, 452, 454, 455, 457, 458, 460, 461, 462, 463, 464, 465,
  466, 467, 468, 469, 470, 471, 472, 473, 474, 475, 476, 478, 479, 480, 481, 482,
  483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493, 494, 495, 497, 499, 500,
  501, 502, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518,
  519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534,
  535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550,
  551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563, 570, 572, 573,
  575, 577, 578, 579, 583, 584, 585, 586, 587, 588, 589, 590, 591, 660, 661, 688,
  710, 736, 748, 750, 768, 880, 881, 882, 883, 884, 886, 887, 890, 891, 895, 902,
  904, 908, 910, 912, 913, 931, 940, 975, 976, 978, 981, 984, 985, 986, 987, 988,
  989, 990, 991, 992, 993, 994, 995, 996, 997, 998, 999, 1000, 1001, 1002, 1003, 1004,
  1005, 1006, 1007, 1012, 1013, 1015, 1016, 1017, 1019, 1021, 1072, 1120, 1121, 1122, 1123, 1124,
  1125, 1126, 1127, 1128, 1129, 1130, 1131, 1132, 1133, 1134, 1135, 1136, 1137, 1138, 1139, 1140,
  1141, 1142, 1143, 1144, 1145, 1146, 1147, 1148, 1149, 1150, 1151, 1152, 1153, 1155, 1162, 1163,
  1164, 1165, 1166, 1167, 1168, 1169, 1170, 1171, 1172, 1173, 1174, 1175, 1176, 1177, 1178, 1179,
  1180, 1181, 1182, 1183, 1184, 1185, 1186, 1187, 1188, 1189, 1190, 1191, 1192, 1193, 1194, 1195,
  1196, 1197, 1198, 1199, 1200, 1201, 1202, 1203, 1204, 1205, 1206, 1207, 1208, 1209, 1210, 1211,
  1212, 1213, 1214, 1215, 1216, 1218, 1219, 1220, 1221, 1222, 1223, 1224, 1225, 1226, 1227, 1228,
  1229, 1230, 1232, 1233, 1234, 1235, 1236, 1237, 1238, 1239, 1240, 1241, 1242, 1243, 1244, 1245,
  1246, 1247, 1248, 1249, 1250, 1251, 1252, 1253, 1254, 1255, 1256, 1257, 1258, 1259, 1260, 1261,
  1262, 1263, 1264, 1265, 1266, 1267, 1268, 1269, 1270, 1271, 1272, 1273, 1274, 1275, 1276, 1277,
  1278, 1279, 1280, 1281, 1282, 1283, 1284, 1285, 1286, 1287, 1288, 1289, 1290, 1291, 1292, 1293,
  1294, 1295, 1296, 1297, 1298, 1299, 1300, 1301, 1302, 1303, 1304, 1305, 1306, 1307, 1308, 1309,
  1310, 1311, 1312, 1313, 1314, 1315, 1316, 1317, 1318, 1319, 1320, 1321, 1322, 1323, 1324, 1325,
  1326, 1327, 1329, 1369, 1376, 1425, 1471, 1473, 1476, 1479, 1488, 1519, 1552, 1568, 1611, 1632,
  1646, 1648, 1649, 1749, 1750, 1759, 1765, 1767, 1770, 1774, 1776, 1786, 1791, 1808, 1809, 1810,
  1840, 1869, 1958, 1969, 1984, 1994, 2027, 2036, 2042, 2045, 2048, 2070, 2074, 2075, 2084, 2085,
  2088, 2089, 2112, 2137, 2144, 2160, 2185, 2199, 2208, 2250, 2275, 2308, 2362, 2365, 2366, 2384,
  2385, 2392, 2402, 2406, 2417, 2433, 2437, 2447, 2451, 2474, 2482, 2486, 2492, 2493, 2494, 2503,
  2507, 2510, 2519, 2524, 2527, 2530, 2534, 2544, 2548, 2556, 2558, 2561, 2565, 2575, 2579, 2602,
  2610, 2613, 2616, 2620, 2622, 2631, 2635, 2641, 2649, 2654, 2662, 2672, 2674, 2677, 2689, 2693,
  2703, 2707, 2730, 2738, 2741, 2748, 2749, 2750, 2759, 2763, 2768, 2784, 2786, 2790, 2809, 2810,
  2817, 2821, 2831, 2835, 2858, 2866, 2869, 2876, 2877, 2878, 2887, 2891, 2901, 2908, 2911, 2914,
  2918, 2929, 2930, 2946, 2947, 2949, 2958, 2962, 2969, 2972, 2974, 2979, 2984, 2990, 3006, 3014,
  3018, 3024, 3031, 3046, 3072, 3077, 3086, 3090, 3114, 3132, 3133, 3134, 3142, 3146, 3157, 3160,
  3165, 3168, 3170, 3174, 3192, 3200, 3201, 3205, 3214, 3218, 3242, 3253, 3260, 3261, 3262, 3270,
  3274, 3285, 3293, 3296, 3298, 3302, 3313, 3315, 3328, 3332, 3342, 3346, 3387, 3389, 3390, 3398,
  3402, 3406, 3412, 3415, 3416, 3423, 3426, 3430, 3450, 3457, 3461, 3482, 3507, 3517, 3520, 3530,
  3535, 3542, 3544, 3558, 3570, 3585, 3633, 3634, 3636, 3648, 3655, 3664, 3713, 3716, 3718, 3724,
  3749, 3751, 3761, 3762, 3764, 3773, 3776, 3782, 3784, 3792, 3804, 3840, 3864, 3872, 3893, 3895,
  3897, 3902, 3904, 3913, 3953, 3974, 3976, 3981, 3993, 4038, 4096, 4139, 4159, 4160, 4176, 4182,
  4186, 4190, 4193, 4194, 4197, 4199, 4206, 4209, 4213, 4226, 4238, 4239, 4240, 4250, 4256, 4295,
  4301, 4304, 4348, 4349, 4352, 4682, 4688, 4696, 4698, 4704, 4746, 4752, 4786, 4792, 4800, 4802,
  4808, 4824, 4882, 4888, 4957, 4969, 4992, 5024, 5112, 5121, 5743, 5760, 5761, 5792, 5870, 5873,
  5888, 5906, 5919, 5938, 5952, 5970, 5984, 5998, 6002, 6016, 6068, 6103, 6108, 6109, 6112, 6128,
  6155, 6159, 6160, 6176, 6272, 6277, 6279, 6313, 6314, 6320, 6400, 6432, 6448, 6470, 6480, 6512,
  6528, 6576, 6608, 6656, 6679, 6688, 6741, 6752, 6783, 6784, 6800, 6823, 6832, 6912, 6917, 6964,
  6981, 6992, 7019, 7040, 7043, 7073, 7086, 7088, 7098, 7142, 7168, 7204, 7232, 7245, 7248, 7258,
  7296, 7305, 7306, 7312, 7357, 7376, 7380, 7401, 7405, 7406, 7412, 7413, 7415, 7418, 7424, 7468,
  7531, 7544, 7545, 7579, 7616, 7680, 7681, 7682, 7683, 7684, 7685, 7686, 7687, 7688, 7689, 7690,
  7691, 7692, 7693, 7694, 7695, 7696, 7697, 7698, 7699, 7700, 7701, 7702, 7703, 7704, 7705, 7706,
  7707, 7708, 7709, 7710, 7711, 7712, 7713, 7714, 7715, 7716, 7717, 7718, 7719, 7720, 7721, 7722,
  7723, 7724, 7725, 7726, 7727, 7728, 7729, 7730, 7731, 7732, 7733, 7734, 7735, 7736, 7737, 7738,
  7739, 7740, 7741, 7742, 7743, 7744, 7745, 7746, 7747, 7748, 7749, 7750, 7751, 7752, 7753, 7754,
  7755, 7756, 7757, 7758, 7759, 7760, 7761, 7762, 7763, 7764, 7765, 7766, 7767, 7768, 7769, 7770,
  7771, 7772, 7773, 7774, 7775, 7776, 7777, 7778, 7779, 7780, 7781, 7782, 7783, 7784, 7785, 7786,
  7787, 7788, 7789, 7790, 7791, 7792, 7793, 7794, 7795, 7796, 7797, 7798, 7799, 7800, 7801, 7802,
  7803, 7804, 7805, 7806, 7807, 7808, 7809, 7810, 7811, 7812, 7813, 7814, 7815, 7816, 7817, 7818,
  7819, 7820, 7821, 7822, 7823, 7824, 7825, 7826, 7827, 7828, 7829, 7838, 7839, 7840, 7841, 7842,
  7843, 7844, 7845, 7846, 7847, 7848, 7849, 7850, 7851, 7852, 7853, 7854, 7855, 7856, 7857, 7858,
  7859, 7860, 7861, 7862, 7863, 7864, 7865, 7866, 7867, 7868, 7869, 7870, 7871, 7872, 7873, 7874,
  7875, 7876, 7877, 7878, 7879, 7880, 7881, 7882, 7883, 7884, 7885, 7886, 7887, 7888, 7889, 7890,
  7891, 7892, 7893, 7894, 7895, 7896, 7897, 7898, 7899, 7900, 7901, 7902, 7903, 7904, 7905, 7906,
  7907, 7908, 7909, 7910, 7911, 7912, 7913, 7914, 7915, 7916, 7917, 7918, 7919, 7920, 7921, 7922,
  7923, 7924, 7925, 7926, 7927, 7928, 7929, 7930, 7931, 7932, 7933, 7934, 7935, 7944, 7952, 7960,
  7968, 7976, 7984, 7992, 8000, 8008, 8016, 8025, 8027, 8029, 8031, 8032, 8040, 8048, 8064, 8072,
  8080, 8088, 8096, 8104, 8112, 8118, 8120, 8126, 8130, 8134, 8136, 8144, 8150, 8152, 8160, 8168,
  8178, 8182, 8184, 8192, 8232, 8239, 8287, 8304, 8305, 8308, 8319, 8320, 8336, 8400, 8450, 8455,
  8458, 8459, 8462, 8464, 8467, 8469, 8473, 8484, 8486, 8488, 8490, 8495, 8496, 8500, 8501, 8505,
  8508, 8510, 8517, 8518, 8526, 8528, 8579, 8580, 8581, 9312, 9450, 10102, 11264, 11312, 11360, 11361,
  11362, 11365, 11367, 11368, 11369, 11370, 11371, 11372, 11373, 11377, 11378, 11379, 11381, 11382, 11388, 11390,
  11393, 11394, 11395, 11396, 11397, 11398, 11399, 11400, 11401, 11402, 11403, 11404, 11405, 11406, 11407, 11408,
  11409, 11410, 11411, 11412, 11413, 11414, 11415, 11416, 11417, 11418, 11419, 11420, 11421, 11422, 11423, 11424,
  11425, 11426, 11427, 11428, 11429, 11430, 11431, 11432, 11433, 11434, 11435, 11436, 11437, 11438, 11439, 11440,
  11441, 11442, 11443, 11444, 11445, 11446, 11447, 11448, 11449, 11450, 11451, 11452, 11453, 11454, 11455, 11456,
  11457, 11458, 11459, 11460, 11461, 11462, 11463, 11464, 11465, 11466, 11467, 11468, 11469, 11470, 11471, 11472,
  11473, 11474, 11475, 11476, 11477, 11478, 11479, 11480, 11481, 11482, 11483, 11484, 11485, 11486, 11487, 11488,
  11489, 11490, 11491, 11499, 11500, 11501, 11502, 11503, 11506, 11507, 11517, 11520, 11559, 11565, 11568, 11631,
  11647, 11648, 11680, 11688, 11696, 11704, 11712, 11720, 11728, 11736, 11744, 11823, 12288, 12293, 12295, 12321,
  12330, 12337, 12344, 12347, 12353, 12441, 12445, 12449, 12540, 12549, 12593, 12690, 12704, 12784, 12832, 12872,
  12881, 12928, 12977, 13312, 19968, 42192, 42240, 42512, 42528, 42538, 42560, 42561, 42562, 42563, 42564, 42565,
  42566, 42567, 42568, 42569, 42570, 42571, 42572, 42573, 42574, 42575, 42576, 42577, 42578, 42579, 42580, 42581,
  42582, 42583, 42584, 42585, 42586, 42587, 42588, 42589, 42590, 42591, 42592, 42593, 42594, 42595, 42596, 42597,
  42598, 42599, 42600, 42601, 42602, 42603, 42604, 42605, 42606, 42607, 42612, 42623, 42624, 42625, 42626, 42627,
  42628, 42629, 42630, 42631, 42632, 42633, 42634, 42635, 42636, 42637, 42638, 42639, 42640, 42641, 42642, 42643,
  42644, 42645, 42646, 42647, 42648, 42649, 42650, 42651, 42652, 42654, 42656, 42726, 42736, 42775, 42786, 42787,
  42788, 42789, 42790, 42791, 42792, 42793, 42794, 42795, 42796, 42797, 42798, 42799, 42802, 42803, 42804, 42805,
  42806, 42807, 42808, 42809, 42810, 42811, 42812, 42813, 42814, 42815, 42816, 42817, 42818, 42819, 42820, 42821,
  42822, 42823, 42824, 42825, 42826, 42827, 42828, 42829, 42830, 42831, 42832, 42833, 42834, 42835, 42836, 42837,
  42838, 42839, 42840, 42841, 42842, 42843, 42844, 42845, 42846, 42847, 42848, 42849, 42850, 42851, 42852, 42853,
  42854, 42855, 42856, 42857, 42858, 42859, 42860, 42861, 42862, 42863, 42864, 42865, 42873, 42874, 42875, 42876,
  42877, 42879, 42880, 42881, 42882, 42883, 42884, 42885, 42886, 42887, 42888, 42891, 42892, 42893, 42894, 42895,
  42896, 42897, 42898, 42899, 42902, 42903, 42904, 42905, 42906, 42907, 42908, 42909, 42910, 42911, 42912, 42913,
  42914, 42915, 42916, 42917, 42918, 42919, 42920, 42921, 42922, 42927, 42928, 42933, 42934, 42935, 42936, 42937,
  42938, 42939, 42940, 42941, 42942, 42943, 42944, 42945, 42946, 42947, 42948, 42952, 42953, 42954, 42955, 42957,
  42960, 42961, 42963, 42965, 42966, 42967, 42968, 42969, 42970, 42971, 42972, 42994, 42997, 42998, 42999, 43002,
  43003, 43010, 43011, 43014, 43015, 43019, 43020, 43043, 43052, 43056, 43072, 43136, 43138, 43188, 43216, 43232,
  43250, 43259, 43261, 43263, 43264, 43274, 43302, 43312, 43335, 43360, 43392, 43396, 43443, 43471, 43472, 43488,
  43493, 43494, 43504, 43514, 43520, 43561, 43584, 43587, 43588, 43596, 43600, 43616, 43642, 43643, 43646, 43696,
  43697, 43698, 43701, 43703, 43705, 43710, 43712, 43713, 43714, 43739, 43744, 43755, 43762, 43765, 43777, 43785,
  43793, 43808, 43816, 43824, 43868, 43872, 43881, 43888, 43968, 44003, 44012, 44016, 44032, 55216, 55243, 63744,
  64112, 64256, 64275, 64285, 64286, 64287, 64298, 64312, 64318, 64320, 64323, 64326, 64467, 64848, 64914, 65008,
  65024, 65056, 65136, 65142, 65296, 65313, 65345, 65382, 65474, 65482, 65490, 65498, 65536, 65549, 65576, 65596,
  65599, 65616, 65664, 65799, 65856, 65930, 66045, 66176, 66208, 66272, 66273, 66304, 66336, 66349, 66369, 66370,
  66378, 66384, 66422, 66432, 66464, 66504, 66513, 66560, 66600, 66640, 66720, 66736, 66776, 66816, 66864, 66928,
  66940, 66956, 66964, 66967, 66979, 66995, 67003, 67008, 67072, 67392, 67424, 67456, 67463, 67506, 67584, 67592,
  67594, 67639, 67644, 67647, 67672, 67680, 67705, 67712, 67751, 67808, 67828, 67835, 67840, 67862, 67872, 67968,
  68028, 68030, 68032, 68050, 68096, 68097, 68101, 68108, 68112, 68117, 68121, 68152, 68159, 68160, 68192, 68221,
  68224, 68253, 68288, 68297, 68325, 68331, 68352, 68416, 68440, 68448, 68472, 68480, 68521, 68608, 68736, 68800,
  68858, 68864, 68900, 68912, 68928, 68938, 68944, 68969, 68975, 68976, 69216, 69248, 69291, 69296, 69314, 69372,
  69376, 69405, 69415, 69424, 69446, 69457, 69488, 69506, 69552, 69573, 69600, 69632, 69635, 69688, 69714, 69744,
  69745, 69747, 69749, 69759, 69763, 69808, 69826, 69840, 69872, 69888, 69891, 69927, 69942, 69956, 69957, 69959,
  69968, 70003, 70006, 70016, 70019, 70067, 70081, 70089, 70094, 70096, 70106, 70108, 70113, 70144, 70163, 70188,
  70206, 70207, 70209, 70272, 70280, 70282, 70287, 70303, 70320, 70367, 70384, 70400, 70405, 70415, 70419, 70442,
  70450, 70453, 70459, 70461, 70462, 70471, 70475, 70480, 70487, 70493, 70498, 70502, 70512, 70528, 70539, 70542,
  70544, 70583, 70584, 70594, 70597, 70599, 70604, 70609, 70610, 70611, 70625, 70656, 70709, 70727, 70736, 70750,
  70751, 70784, 70832, 70852, 70855, 70864, 71040, 71087, 71096, 71128, 71132, 71168, 71216, 71236, 71248, 71296,
  71339, 71352, 71360, 71376, 71424, 71453, 71472, 71488, 71680, 71724, 71840, 71872, 71904, 71935, 71945, 71948,
  71957, 71960, 71984, 71991, 71995, 71999, 72000, 72001, 72002, 72016, 72096, 72106, 72145, 72154, 72161, 72163,
  72164, 72192, 72193, 72203, 72243, 72250, 72251, 72263, 72272, 72273, 72284, 72330, 72349, 72368, 72640, 72688,
  72704, 72714, 72751, 72760, 72768, 72784, 72818, 72850, 72873, 72960, 72968, 72971, 73009, 73018, 73020, 73023,
  73030, 73031, 73040, 73056, 73063, 73066, 73098, 73104, 73107, 73112, 73120, 73440, 73459, 73472, 73474, 73475,
  73476, 73490, 73524, 73534, 73552, 73562, 73648, 73664, 73728, 74752, 74880, 77712, 77824, 78912, 78913, 78919,
  78944, 82944, 90368, 90398, 90416, 92160, 92736, 92768, 92784, 92864, 92880, 92912, 92928, 92976, 92992, 93008,
  93019, 93027, 93053, 93504, 93552, 93760, 93792, 93824, 93952, 94031, 94032, 94033, 94095, 94099, 94176, 94179,
  94180, 94192, 94208, 100352, 101631, 110576, 110581, 110589, 110592, 110898, 110928, 110933, 110948, 110960, 113664, 113776,
  113792, 113808, 113821, 118000, 118528, 118576, 119141, 119149, 119163, 119173, 119210, 119362, 119488, 119520, 119648, 119808,
  119834, 119860, 119886, 119894, 119912, 119938, 119964, 119966, 119970, 119973, 119977, 119982, 119990, 119995, 119997, 120005,
  120016, 120042, 120068, 120071, 120077, 120086, 120094, 120120, 120123, 120128, 120134, 120138, 120146, 120172, 120198, 120224,
  120250, 120276, 120302, 120328, 120354, 120380, 120406, 120432, 120458, 120488, 120514, 120540, 120546, 120572, 120598, 120604,
  120630, 120656, 120662, 120688, 120714, 120720, 120746, 120772, 120778, 120779, 120782, 121344, 121403, 121461, 121476, 121499,
  121505, 122624, 122634, 122635, 122661, 122880, 122888, 122907, 122915, 122918, 122928, 123023, 123136, 123184, 123191, 123200,
  123214, 123536, 123566, 123584, 123628, 123632, 124112, 124140, 124144, 124368, 124398, 124400, 124401, 124896, 124904, 124909,
  124912, 124928, 125127, 125136, 125184, 125218, 125252, 125259, 125264, 126065, 126125, 126129, 126209, 126255, 126464, 126469,
  126497, 126500, 126503, 126505, 126516, 126521, 126523, 126530, 126535, 126537, 126539, 126541, 126545, 126548, 126551, 126553,
  126555, 126557, 126559, 126561, 126564, 126567, 126572, 126580, 126585, 126590, 126592, 126603, 126625, 126629, 126635, 127232,
  130032, 131072, 173824, 177984, 178208, 183984, 191472, 194560, 196608, 201552, 917760,
]

const UNI_RANGE_ENDS: List[Int] = [
  13, 32, 57, 90, 122, 133, 160, 170, 179, 181, 185, 186, 190, 214, 222, 246,
  255, 256, 257, 258, 259, 260, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270,
  271, 272, 273, 274, 275, 276, 277, 278, 279, 280, 281, 282, 283, 284, 285, 286,
  287, 288, 289, 290, 291, 292, 293, 294, 295, 296, 297, 298, 299, 300, 301, 302,
  303, 304, 305, 306, 307, 308, 309, 310, 312, 313, 314, 315, 316, 317, 318, 319,
  320, 321, 322, 323, 324, 325, 326, 327, 329, 330, 331, 332, 333, 334, 335, 336,
  337, 338, 339, 340, 341, 342, 343, 344, 345, 346, 347, 348, 349, 350, 351, 352,
  353, 354, 355, 356, 357, 358, 359, 360, 361, 362, 363, 364, 365, 366, 367, 368,
  369, 370, 371, 372, 373, 374, 375, 377, 378, 379, 380, 381, 384, 386, 387, 388,
  389, 391, 392, 395, 397, 401, 402, 404, 405, 408, 411, 413, 414, 416, 417, 418,
  419, 420, 421, 423, 424, 425, 427, 428, 429, 431, 432, 435, 436, 437, 438, 440,
  442, 443, 444, 447, 451, 453, 454, 456, 457, 459, 460, 461, 462, 463, 464, 465,
  466, 467, 468, 469, 470, 471, 472, 473, 474, 475, 477, 478, 479, 480, 481, 482,
  483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493, 494, 496, 498, 499, 500,
  501, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518,
  519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534,
  535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550,
  551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 569, 571, 572, 574,
  576, 577, 578, 582, 583, 584, 585, 586, 587, 588, 589, 590, 659, 660, 687, 705,
  721, 740, 748, 750, 879, 880, 881, 882, 883, 884, 886, 887, 890, 893, 895, 902,
  906, 908, 911, 912, 929, 939, 974, 975, 977, 980, 983, 984, 985, 986, 987, 988,
  989, 990, 991, 992, 993, 994, 995, 996, 997, 998, 999, 1000, 1001, 1002, 1003, 1004,
  1005, 1006, 1011, 1012, 1013, 1015, 1016, 1018, 1020, 1071, 1119, 1120, 1121, 1122, 1123, 1124,
  1125, 1126, 1127, 1128, 1129, 1130, 1131, 1132, 1133, 1134, 1135, 1136, 1137, 1138, 1139, 1140,
  1141, 1142, 1143, 1144, 1145, 1146, 1147, 1148, 1149, 1150, 1151, 1152, 1153, 1161, 1162, 1163,
  1164, 1165, 1166, 1167, 1168, 1169, 1170, 1171, 1172, 1173, 1174, 1175, 1176, 1177, 1178, 1179,
  1180, 1181, 1182, 1183, 1184, 1185, 1186, 1187, 1188, 1189, 1190, 1191, 1192, 1193, 1194, 1195,
  1196, 1197, 1198, 1199, 1200, 1201, 1202, 1203, 1204, 1205, 1206, 1207, 1208, 1209, 1210, 1211,
  1212, 1213, 1214, 1215, 1217, 1218, 1219, 1220, 1221, 1222, 1223, 1224, 1225, 1226, 1227, 1228,
  1229, 1231, 1232, 1233, 1234, 1235, 1236, 1237, 1238, 1239, 1240, 1241, 1242, 1243, 1244, 1245,
  1246, 1247, 1248, 1249, 1250, 1251, 1252, 1253, 1254, 1255, 1256, 1257, 1258, 1259, 1260, 1261,
  1262, 1263, 1264, 1265, 1266, 1267, 1268, 1269, 1270, 1271, 1272, 1273, 1274, 1275, 1276, 1277,
  1278, 1279, 1280, 1281, 1282, 1283, 1284, 1285, 1286, 1287, 1288, 1289, 1290, 1291, 1292, 1293,
  1294, 1295, 1296, 1297, 1298, 1299, 1300, 1301, 1302, 1303, 1304, 1305, 1306, 1307, 1308, 1309,
  1310, 1311, 1312, 1313, 1314, 1315, 1316, 1317, 1318, 1319, 1320, 1321, 1322, 1323, 1324, 1325,
  1326, 1327, 1366, 1369, 1416, 1469, 1471, 1474, 1477, 1479, 1514, 1522, 1562, 1610, 1631, 1641,
  1647, 1648, 1747, 1749, 1756, 1764, 1766, 1768, 1773, 1775, 1785, 1788, 1791, 1808, 1809, 1839,
  1866, 1957, 1968, 1969, 1993, 2026, 2035, 2037, 2042, 2045, 2069, 2073, 2074, 2083, 2084, 2087,
  2088, 2093, 2136, 2139, 2154, 2183, 2190, 2207, 2249, 2273, 2307, 2361, 2364, 2365, 2383, 2384,
  2391, 2401, 2403, 2415, 2432, 2435, 2444, 2448, 2472, 2480, 2482, 2489, 2492, 2493, 2500, 2504,
  2509, 2510, 2519, 2525, 2529, 2531, 2543, 2545, 2553, 2556, 2558, 2563, 2570, 2576, 2600, 2608,
  2611, 2614, 2617, 2620, 2626, 2632, 2637, 2641, 2652, 2654, 2671, 2673, 2676, 2677, 2691, 2701,
  2705, 2728, 2736, 2739, 2745, 2748, 2749, 2757, 2761, 2765, 2768, 2785, 2787, 2799, 2809, 2815,
  2819, 2828, 2832, 2856, 2864, 2867, 2873, 2876, 2877, 2884, 2888, 2893, 2903, 2909, 2913, 2915,
  2927, 2929, 2935, 2946, 2947, 2954, 2960, 2965, 2970, 2972, 2975, 2980, 2986, 3001, 3010, 3016,
  3021, 3024, 3031, 3058, 3076, 3084, 3088, 3112, 3129, 3132, 3133, 3140, 3144, 3149, 3158, 3162,
  3165, 3169, 3171, 3183, 3198, 3200, 3203, 3212, 3216, 3240, 3251, 3257, 3260, 3261, 3268, 3272,
  3277, 3286, 3294, 3297, 3299, 3311, 3314, 3315, 3331, 3340, 3344, 3386, 3388, 3389, 3396, 3400,
  3405, 3406, 3414, 3415, 3422, 3425, 3427, 3448, 3455, 3459, 3478, 3505, 3515, 3517, 3526, 3530,
  3540, 3542, 3551, 3567, 3571, 3632, 3633, 3635, 3642, 3654, 3662, 3673, 3714, 3716, 3722, 3747,
  3749, 3760, 3761, 3763, 3772, 3773, 3780, 3782, 3790, 3801, 3807, 3840, 3865, 3891, 3893, 3895,
  3897, 3903, 3911, 3948, 3972, 3975, 3980, 3991, 4028, 4038, 4138, 4158, 4159, 4169, 4181, 4185,
  4189, 4192, 4193, 4196, 4198, 4205, 4208, 4212, 4225, 4237, 4238, 4239, 4249, 4253, 4293, 4295,
  4301, 4346, 4348, 4351, 4680, 4685, 4694, 4696, 4701, 4744, 4749, 4784, 4789, 4798, 4800, 4805,
  4822, 4880, 4885, 4954, 4959, 4988, 5007, 5109, 5117, 5740, 5759, 5760, 5786, 5866, 5872, 5880,
  5905, 5909, 5937, 5940, 5969, 5971, 5996, 6000, 6003, 6067, 6099, 6103, 6108, 6109, 6121, 6137,
  6157, 6159, 6169, 6264, 6276, 6278, 6312, 6313, 6314, 6389, 6430, 6443, 6459, 6479, 6509, 6516,
  6571, 6601, 6618, 6678, 6683, 6740, 6750, 6780, 6783, 6793, 6809, 6823, 6862, 6916, 6963, 6980,
  6988, 7001, 7027, 7042, 7072, 7085, 7087, 7097, 7141, 7155, 7203, 7223, 7241, 7247, 7257, 7293,
  7304, 7305, 7306, 7354, 7359, 7378, 7400, 7404, 7405, 7411, 7412, 7414, 7417, 7418, 7467, 7530,
  7543, 7544, 7578, 7615, 7679, 7680, 7681, 7682, 7683, 7684, 7685, 7686, 7687, 7688, 7689, 7690,
  7691, 7692, 7693, 7694, 7695, 7696, 7697, 7698, 7699, 7700, 7701, 7702, 7703, 7704, 7705, 7706,
  7707, 7708, 7709, 7710, 7711, 7712, 7713, 7714, 7715, 7716, 7717, 7718, 7719, 7720, 7721, 7722,
  7723, 7724, 7725, 7726, 7727, 7728, 7729, 7730, 7731, 7732, 7733, 7734, 7735, 7736, 7737, 7738,
  7739, 7740, 7741, 7742, 7743, 7744, 7745, 7746, 7747, 7748, 7749, 7750, 7751, 7752, 7753, 7754,
  7755, 7756, 7757, 7758, 7759, 7760, 7761, 7762, 7763, 7764, 7765, 7766, 7767, 7768, 7769, 7770,
  7771, 7772, 7773, 7774, 7775, 7776, 7777, 7778, 7779, 7780, 7781, 7782, 7783, 7784, 7785, 7786,
  7787, 7788, 7789, 7790, 7791, 7792, 7793, 7794, 7795, 7796, 7797, 7798, 7799, 7800, 7801, 7802,
  7803, 7804, 7805, 7806, 7807, 7808, 7809, 7810, 7811, 7812, 7813, 7814, 7815, 7816, 7817, 7818,
  7819, 7820, 7821, 7822, 7823, 7824, 7825, 7826, 7827, 7828, 7837, 7838, 7839, 7840, 7841, 7842,
  7843, 7844, 7845, 7846, 7847, 7848, 7849, 7850, 7851, 7852, 7853, 7854, 7855, 7856, 7857, 7858,
  7859, 7860, 7861, 7862, 7863, 7864, 7865, 7866, 7867, 7868, 7869, 7870, 7871, 7872, 7873, 7874,
  7875, 7876, 7877, 7878, 7879, 7880, 7881, 7882, 7883, 7884, 7885, 7886, 7887, 7888, 7889, 7890,
  7891, 7892, 7893, 7894, 7895, 7896, 7897, 7898, 7899, 7900, 7901, 7902, 7903, 7904, 7905, 7906,
  7907, 7908, 7909, 7910, 7911, 7912, 7913, 7914, 7915, 7916, 7917, 7918, 7919, 7920, 7921, 7922,
  7923, 7924, 7925, 7926, 7927, 7928, 7929, 7930, 7931, 7932, 7933, 7934, 7943, 7951, 7957, 7965,
  7975, 7983, 7991, 7999, 8005, 8013, 8023, 8025, 8027, 8029, 8031, 8039, 8047, 8061, 8071, 8079,
  8087, 8095, 8103, 8111, 8116, 8119, 8124, 8126, 8132, 8135, 8140, 8147, 8151, 8155, 8167, 8172,
  8180, 8183, 8188, 8202, 8233, 8239, 8287, 8304, 8305, 8313, 8319, 8329, 8348, 8432, 8450, 8455,
  8458, 8461, 8463, 8466, 8467, 8469, 8477, 8484, 8486, 8488, 8493, 8495, 8499, 8500, 8504, 8505,
  8509, 8511, 8517, 8521, 8526, 8578, 8579, 8580, 8585, 9371, 9471, 10131, 11311, 11359, 11360, 11361,
  11364, 11366, 11367, 11368, 11369, 11370, 11371, 11372, 11376, 11377, 11378, 11380, 11381, 11387, 11389, 11392,
  11393, 11394, 11395, 11396, 11397, 11398, 11399, 11400, 11401, 11402, 11403, 11404, 11405, 11406, 11407, 11408,
  11409, 11410, 11411, 11412, 11413, 11414, 11415, 11416, 11417, 11418, 11419, 11420, 11421, 11422, 11423, 11424,
  11425, 11426, 11427, 11428, 11429, 11430, 11431, 11432, 11433, 11434, 11435, 11436, 11437, 11438, 11439, 11440,
  11441, 11442, 11443, 11444, 11445, 11446, 11447, 11448, 11449, 11450, 11451, 11452, 11453, 11454, 11455, 11456,
  11457, 11458, 11459, 11460, 11461, 11462, 11463, 11464, 11465, 11466, 11467, 11468, 11469, 11470, 11471, 11472,
  11473, 11474, 11475, 11476, 11477, 11478, 11479, 11480, 11481, 11482, 11483, 11484, 11485, 11486, 11487, 11488,
  11489, 11490, 11492, 11499, 11500, 11501, 11502, 11505, 11506, 11507, 11517, 11557, 11559, 11565, 11623, 11631,
  11647, 11670, 11686, 11694, 11702, 11710, 11718, 11726, 11734, 11742, 11775, 11823, 12288, 12294, 12295, 12329,
  12335, 12341, 12346, 12348, 12438, 12442, 12447, 12538, 12543, 12591, 12686, 12693, 12735, 12799, 12841, 12879,
  12895, 12937, 12991, 19903, 42124, 42237, 42508, 42527, 42537, 42539, 42560, 42561, 42562, 42563, 42564, 42565,
  42566, 42567, 42568, 42569, 42570, 42571, 42572, 42573, 42574, 42575, 42576, 42577, 42578, 42579, 42580, 42581,
  42582, 42583, 42584, 42585, 42586, 42587, 42588, 42589, 42590, 42591, 42592, 42593, 42594, 42595, 42596, 42597,
  42598, 42599, 42600, 42601, 42602, 42603, 42604, 42605, 42606, 42610, 42621, 42623, 42624, 42625, 42626, 42627,
  42628, 42629, 42630, 42631, 42632, 42633, 42634, 42635, 42636, 42637, 42638, 42639, 42640, 42641, 42642, 42643,
  42644, 42645, 42646, 42647, 42648, 42649, 42650, 42651, 42653, 42655, 42725, 42735, 42737, 42783, 42786, 42787,
  42788, 42789, 42790, 42791, 42792, 42793, 42794, 42795, 42796, 42797, 42798, 42801, 42802, 42803, 42804, 42805,
  42806, 42807, 42808, 42809, 42810, 42811, 42812, 42813, 42814, 42815, 42816, 42817, 42818, 42819, 42820, 42821,
  42822, 42823, 42824, 42825, 42826, 42827, 42828, 42829, 42830, 42831, 42832, 42833, 42834, 42835, 42836, 42837,
  42838, 42839, 42840, 42841, 42842, 42843, 42844, 42845, 42846, 42847, 42848, 42849, 42850, 42851, 42852, 42853,
  42854, 42855, 42856, 42857, 42858, 42859, 42860, 42861, 42862, 42863, 42864, 42872, 42873, 42874, 42875, 42876,
  42878, 42879, 42880, 42881, 42882, 42883, 42884, 42885, 42886, 42887, 42888, 42891, 42892, 42893, 42894, 42895,
  42896, 42897, 42898, 42901, 42902, 42903, 42904, 42905, 42906, 42907, 42908, 42909, 42910, 42911, 42912, 42913,
  42914, 42915, 42916, 42917, 42918, 42919, 42920, 42921, 42926, 42927, 42932, 42933, 42934, 42935, 42936, 42937,
  42938, 42939, 42940, 42941, 42942, 42943, 42944, 42945, 42946, 42947, 42951, 42952, 42953, 42954, 42956, 42957,
  42960, 42961, 42963, 42965, 42966, 42967, 42968, 42969, 42970, 42971, 42972, 42996, 42997, 42998, 43001, 43002,
  43009, 43010, 43013, 43014, 43018, 43019, 43042, 43047, 43052, 43061, 43123, 43137, 43187, 43205, 43225, 43249,
  43255, 43259, 43262, 43263, 43273, 43301, 43309, 43334, 43347, 43388, 43395, 43442, 43456, 43471, 43481, 43492,
  43493, 43503, 43513, 43518, 43560, 43574, 43586, 43587, 43595, 43597, 43609, 43638, 43642, 43645, 43695, 43696,
  43697, 43700, 43702, 43704, 43709, 43711, 43712, 43713, 43714, 43741, 43754, 43759, 43764, 43766, 43782, 43790,
  43798, 43814, 43822, 43866, 43871, 43880, 43881, 43967, 44002, 44010, 44013, 44025, 55203, 55238, 55291, 64109,
  64217, 64262, 64279, 64285, 64286, 64296, 64310, 64316, 64318, 64321, 64324, 64433, 64829, 64911, 64967, 65019,
  65039, 65071, 65140, 65276, 65305, 65338, 65370, 65470, 65479, 65487, 65495, 65500, 65547, 65574, 65594, 65597,
  65613, 65629, 65786, 65843, 65912, 65931, 66045, 66204, 66256, 66272, 66299, 66335, 66339, 66368, 66369, 66377,
  66378, 66421, 66426, 66461, 66499, 66511, 66517, 66599, 66639, 66717, 66729, 66771, 66811, 66855, 66915, 66938,
  66954, 66962, 66965, 66977, 66993, 67001, 67004, 67059, 67382, 67413, 67431, 67461, 67504, 67514, 67589, 67592,
  67637, 67640, 67644, 67669, 67679, 67702, 67711, 67742, 67759, 67826, 67829, 67839, 67861, 67867, 67897, 68023,
  68029, 68031, 68047, 68095, 68096, 68099, 68102, 68111, 68115, 68119, 68149, 68154, 68159, 68168, 68220, 68222,
  68252, 68255, 68295, 68324, 68326, 68335, 68405, 68437, 68447, 68466, 68479, 68497, 68527, 68680, 68786, 68850,
  68863, 68899, 68903, 68921, 68937, 68943, 68965, 68973, 68975, 68997, 69246, 69289, 69292, 69297, 69316, 69375,
  69404, 69414, 69415, 69445, 69456, 69460, 69505, 69509, 69572, 69579, 69622, 69634, 69687, 69702, 69743, 69744,
  69746, 69748, 69749, 69762, 69807, 69818, 69826, 69864, 69881, 69890, 69926, 69940, 69951, 69956, 69958, 69959,
  70002, 70003, 70006, 70018, 70066, 70080, 70084, 70092, 70095, 70105, 70106, 70108, 70132, 70161, 70187, 70199,
  70206, 70208, 70209, 70278, 70280, 70285, 70301, 70312, 70366, 70378, 70393, 70403, 70412, 70416, 70440, 70448,
  70451, 70457, 70460, 70461, 70468, 70472, 70477, 70480, 70487, 70497, 70499, 70508, 70516, 70537, 70539, 70542,
  70581, 70583, 70592, 70594, 70597, 70602, 70608, 70609, 70610, 70611, 70626, 70708, 70726, 70730, 70745, 70750,
  70753, 70831, 70851, 70853, 70855, 70873, 71086, 71093, 71104, 71131, 71133, 71215, 71232, 71236, 71257, 71338,
  71351, 71352, 71369, 71395, 71450, 71467, 71483, 71494, 71723, 71738, 71871, 71903, 71922, 71942, 71945, 71955,
  71958, 71983, 71989, 71992, 71998, 71999, 72000, 72001, 72003, 72025, 72103, 72144, 72151, 72160, 72161, 72163,
  72164, 72192, 72202, 72242, 72249, 72250, 72254, 72263, 72272, 72283, 72329, 72345, 72349, 72440, 72672, 72697,
  72712, 72750, 72758, 72767, 72768, 72812, 72847, 72871, 72886, 72966, 72969, 73008, 73014, 73018, 73021, 73029,
  73030, 73031, 73049, 73061, 73064, 73097, 73102, 73105, 73111, 73112, 73129, 73458, 73462, 73473, 73474, 73475,
  73488, 73523, 73530, 73538, 73561, 73562, 73648, 73684, 74649, 74862, 75075, 77808, 78895, 78912, 78918, 78933,
  82938, 83526, 90397, 90415, 90425, 92728, 92766, 92777, 92862, 92873, 92909, 92916, 92975, 92982, 92995, 93017,
  93025, 93047, 93071, 93548, 93561, 93791, 93823, 93846, 94026, 94031, 94032, 94087, 94098, 94111, 94177, 94179,
  94180, 94193, 100343, 101589, 101640, 110579, 110587, 110590, 110882, 110898, 110930, 110933, 110951, 111355, 113770, 113788,
  113800, 113817, 113822, 118009, 118573, 118598, 119145, 119154, 119170, 119179, 119213, 119364, 119507, 119539, 119672, 119833,
  119859, 119885, 119892, 119911, 119937, 119963, 119964, 119967, 119970, 119974, 119980, 119989, 119993, 119995, 120003, 120015,
  120041, 120067, 120069, 120074, 120084, 120092, 120119, 120121, 120126, 120132, 120134, 120144, 120171, 120197, 120223, 120249,
  120275, 120301, 120327, 120353, 120379, 120405, 120431, 120457, 120485, 120512, 120538, 120545, 120570, 120596, 120603, 120628,
  120654, 120661, 120686, 120712, 120719, 120744, 120770, 120777, 120778, 120779, 120831, 121398, 121452, 121461, 121476, 121503,
  121519, 122633, 122634, 122654, 122666, 122886, 122904, 122913, 122916, 122922, 122989, 123023, 123180, 123190, 123197, 123209,
  123214, 123565, 123566, 123627, 123631, 123641, 124139, 124143, 124153, 124397, 124399, 124400, 124410, 124902, 124907, 124910,
  124926, 125124, 125135, 125142, 125217, 125251, 125258, 125259, 125273, 126123, 126127, 126132, 126253, 126269, 126467, 126495,
  126498, 126500, 126503, 126514, 126519, 126521, 126523, 126530, 126535, 126537, 126539, 126543, 126546, 126548, 126551, 126553,
  126555, 126557, 126559, 126562, 126564, 126570, 126578, 126583, 126588, 126590, 126601, 126619, 126627, 126633, 126651, 127244,
  130041, 173791, 177977, 178205, 183969, 191456, 192093, 195101, 201546, 205743, 917999,
]

const UNI_RANGE_MASKS: List[Int] = [
  32, 32, 16, 3, 5, 32, 32, 7, 16, 5, 16, 7, 16, 3, 3, 5,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 7, 3, 5, 7, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 7, 5, 7,
  7, 7, 7, 7, 8, 3, 5, 3, 5, 7, 3, 5, 7, 5, 3, 3,
  3, 3, 3, 5, 3, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 8, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 7, 5, 8, 8, 8, 8, 8, 7, 7, 8, 7, 8, 16,
  7, 8, 7, 7, 8, 8, 7, 8, 8, 7, 16, 7, 7, 7, 8, 7,
  8, 7, 8, 7, 16, 7, 8, 7, 7, 8, 7, 8, 7, 8, 7, 8,
  7, 8, 7, 8, 7, 7, 7, 8, 7, 8, 8, 7, 8, 7, 8, 7,
  8, 7, 8, 16, 7, 8, 7, 7, 7, 7, 7, 7, 8, 7, 8, 8,
  8, 7, 8, 7, 7, 8, 16, 7, 16, 7, 8, 8, 7, 7, 7, 7,
  7, 7, 7, 8, 8, 8, 8, 8, 7, 7, 16, 8, 7, 8, 8, 7,
  7, 7, 7, 7, 7, 8, 7, 8, 8, 8, 7, 7, 8, 16, 7, 8,
  8, 7, 7, 7, 7, 7, 7, 8, 7, 8, 8, 8, 8, 7, 7, 8,
  16, 7, 16, 8, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 8, 8,
  8, 7, 8, 16, 8, 7, 7, 7, 7, 8, 7, 8, 8, 8, 8, 7,
  7, 7, 8, 16, 16, 7, 8, 7, 7, 7, 7, 7, 8, 7, 8, 8,
  8, 8, 7, 7, 8, 16, 7, 8, 8, 7, 7, 7, 8, 7, 8, 8,
  8, 7, 7, 8, 16, 7, 8, 16, 7, 8, 7, 7, 7, 7, 7, 8,
  8, 8, 8, 16, 8, 7, 8, 7, 8, 7, 8, 16, 7, 7, 7, 7,
  7, 7, 8, 7, 8, 7, 7, 7, 8, 16, 7, 7, 8, 16, 8, 8,
  8, 8, 7, 7, 8, 8, 7, 8, 8, 8, 7, 8, 7, 16, 7, 8,
  7, 8, 7, 8, 7, 8, 7, 8, 7, 8, 7, 8, 16, 8, 3, 3,
  3, 5, 7, 5, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7,
  7, 7, 7, 7, 8, 16, 7, 3, 5, 7, 7, 32, 7, 7, 16, 7,
  7, 8, 7, 8, 7, 8, 7, 7, 8, 7, 8, 7, 7, 8, 16, 16,
  8, 8, 16, 7, 7, 8, 7, 8, 7, 7, 7, 8, 8, 16, 7, 7,
  7, 7, 16, 7, 8, 7, 8, 8, 8, 16, 16, 7, 8, 8, 7, 8,
  7, 16, 8, 8, 7, 8, 7, 16, 7, 8, 7, 8, 16, 7, 16, 7,
  5, 3, 5, 3, 3, 8, 8, 7, 8, 7, 8, 7, 8, 7, 5, 7,
  5, 7, 5, 7, 8, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 3, 3, 3, 5, 3, 5, 5, 3,
  5, 3, 5, 3, 5, 5, 3, 5, 5, 5, 3, 5, 5, 3, 5, 3,
  5, 5, 3, 32, 32, 32, 32, 16, 7, 16, 7, 16, 7, 8, 3, 3,
  5, 3, 5, 3, 5, 3, 3, 3, 3, 3, 3, 5, 3, 5, 7, 5,
  5, 3, 3, 5, 5, 16, 3, 5, 16, 16, 16, 16, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 7, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 8, 3, 5, 16, 5, 5, 5, 7, 7,
  8, 7, 7, 7, 7, 7, 7, 7, 7, 7, 8, 7, 32, 7, 16, 16,
  8, 7, 16, 7, 7, 8, 7, 7, 7, 7, 7, 16, 7, 7, 16, 16,
  16, 16, 16, 7, 7, 7, 7, 7, 16, 7, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 7, 8, 8, 7, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 7, 8, 7, 16, 8, 7, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 7, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 7, 3, 5, 3, 5, 7,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5,
  3, 5, 5, 5, 3, 5, 3, 5, 3, 5, 3, 7, 3, 5, 7, 5,
  7, 8, 7, 8, 7, 8, 7, 8, 8, 16, 7, 8, 7, 8, 16, 8,
  7, 7, 7, 8, 16, 7, 8, 7, 8, 7, 8, 7, 8, 7, 16, 7,
  8, 7, 16, 7, 7, 8, 7, 8, 7, 8, 16, 7, 7, 8, 7, 8,
  7, 8, 7, 8, 7, 8, 7, 8, 7, 7, 7, 8, 7, 8, 7, 7,
  7, 7, 7, 5, 7, 5, 7, 5, 7, 8, 8, 16, 7, 7, 7, 7,
  7, 5, 5, 7, 8, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7,
  8, 8, 7, 7, 16, 3, 5, 7, 7, 7, 7, 7, 7, 7, 7, 7,
  7, 7, 7, 16, 16, 16, 8, 7, 7, 8, 16, 7, 16, 7, 16, 7,
  16, 7, 8, 7, 7, 7, 16, 3, 5, 7, 16, 3, 5, 7, 7, 3,
  3, 3, 3, 5, 5, 5, 5, 7, 7, 7, 7, 7, 7, 7, 7, 7,
  7, 7, 7, 7, 16, 7, 16, 7, 16, 7, 7, 16, 7, 16, 7, 7,
  16, 7, 16, 16, 7, 8, 8, 8, 7, 7, 7, 8, 8, 16, 7, 16,
  7, 16, 7, 7, 8, 16, 7, 7, 16, 7, 16, 7, 16, 7, 3, 5,
  16, 7, 8, 16, 16, 7, 3, 8, 7, 5, 16, 7, 8, 7, 7, 8,
  7, 16, 7, 7, 8, 16, 7, 8, 7, 16, 7, 8, 7, 8, 16, 8,
  7, 8, 7, 8, 7, 8, 8, 7, 16, 8, 7, 8, 16, 7, 8, 7,
  7, 8, 7, 8, 7, 8, 7, 8, 8, 16, 7, 7, 16, 7, 7, 8,
  8, 7, 8, 7, 7, 7, 7, 7, 7, 8, 16, 8, 7, 7, 7, 7,
  7, 7, 8, 7, 8, 8, 8, 7, 8, 7, 8, 8, 8, 7, 7, 7,
  7, 7, 8, 8, 8, 8, 8, 7, 8, 7, 8, 7, 8, 7, 16, 8,
  7, 7, 8, 7, 7, 16, 7, 8, 8, 7, 8, 7, 8, 7, 16, 7,
  8, 7, 16, 16, 7, 8, 16, 7, 7, 8, 3, 5, 16, 7, 7, 7,
  7, 7, 8, 8, 8, 7, 8, 7, 8, 16, 7, 7, 8, 8, 7, 7,
  8, 7, 8, 7, 8, 7, 8, 8, 7, 8, 7, 8, 7, 7, 7, 16,
  7, 7, 8, 8, 7, 16, 7, 8, 8, 7, 7, 7, 8, 8, 8, 8,
  7, 8, 16, 7, 7, 7, 8, 8, 8, 7, 16, 7, 8, 8, 7, 8,
  7, 7, 8, 8, 16, 8, 7, 16, 7, 16, 7, 7, 7, 8, 7, 8,
  7, 7, 7, 8, 16, 7, 7, 16, 7, 16, 7, 8, 7, 8, 7, 16,
  16, 7, 7, 7, 16, 3, 5, 16, 7, 8, 7, 8, 8, 7, 7, 7,
  8, 8, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7,
  7, 7, 8, 16, 8, 8, 8, 8, 8, 8, 8, 8, 16, 16, 16, 3,
  5, 3, 5, 5, 3, 5, 3, 3, 3, 3, 3, 3, 5, 5, 5, 5,
  3, 5, 3, 3, 3, 3, 5, 3, 3, 3, 3, 3, 5, 3, 5, 3,
  5, 3, 5, 3, 5, 3, 5, 3, 5, 3, 5, 5, 3, 5, 5, 3,
  5, 5, 3, 5, 5, 3, 5, 5, 3, 5, 16, 8, 8, 8, 8, 8,
  8, 5, 7, 5, 5, 8, 8, 8, 8, 8, 7, 8, 7, 8, 7, 16,
  7, 7, 8, 7, 8, 16, 7, 8, 16, 7, 8, 7, 16, 7, 7, 7,
  7, 7, 16, 8, 3, 5, 8, 7, 16, 16, 16, 16, 16, 16, 7, 7,
  7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7,
  7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 16,
  16, 7, 7, 7, 7, 7, 7, 7, 7, 7, 8,
]

const UNI_BYTE_CHARS: List[Str] = [
  "\u{100}", "\u{101}", "\u{102}", "\u{103}", "\u{104}", "\u{105}", "\u{106}", "\u{107}", "\u{108}", "\u{109}", "\u{10a}", "\u{10b}", "\u{10c}", "\u{10d}", "\u{10e}", "\u{10f}",
  "\u{110}", "\u{111}", "\u{112}", "\u{113}", "\u{114}", "\u{115}", "\u{116}", "\u{117}", "\u{118}", "\u{119}", "\u{11a}", "\u{11b}", "\u{11c}", "\u{11d}", "\u{11e}", "\u{11f}",
  "\u{120}", "\u{21}", "\u{22}", "\u{23}", "\u{24}", "\u{25}", "\u{26}", "\u{27}", "\u{28}", "\u{29}", "\u{2a}", "\u{2b}", "\u{2c}", "\u{2d}", "\u{2e}", "\u{2f}",
  "\u{30}", "\u{31}", "\u{32}", "\u{33}", "\u{34}", "\u{35}", "\u{36}", "\u{37}", "\u{38}", "\u{39}", "\u{3a}", "\u{3b}", "\u{3c}", "\u{3d}", "\u{3e}", "\u{3f}",
  "\u{40}", "\u{41}", "\u{42}", "\u{43}", "\u{44}", "\u{45}", "\u{46}", "\u{47}", "\u{48}", "\u{49}", "\u{4a}", "\u{4b}", "\u{4c}", "\u{4d}", "\u{4e}", "\u{4f}",
  "\u{50}", "\u{51}", "\u{52}", "\u{53}", "\u{54}", "\u{55}", "\u{56}", "\u{57}", "\u{58}", "\u{59}", "\u{5a}", "\u{5b}", "\u{5c}", "\u{5d}", "\u{5e}", "\u{5f}",
  "\u{60}", "\u{61}", "\u{62}", "\u{63}", "\u{64}", "\u{65}", "\u{66}", "\u{67}", "\u{68}", "\u{69}", "\u{6a}", "\u{6b}", "\u{6c}", "\u{6d}", "\u{6e}", "\u{6f}",
  "\u{70}", "\u{71}", "\u{72}", "\u{73}", "\u{74}", "\u{75}", "\u{76}", "\u{77}", "\u{78}", "\u{79}", "\u{7a}", "\u{7b}", "\u{7c}", "\u{7d}", "\u{7e}", "\u{121}",
  "\u{122}", "\u{123}", "\u{124}", "\u{125}", "\u{126}", "\u{127}", "\u{128}", "\u{129}", "\u{12a}", "\u{12b}", "\u{12c}", "\u{12d}", "\u{12e}", "\u{12f}", "\u{130}", "\u{131}",
  "\u{132}", "\u{133}", "\u{134}", "\u{135}", "\u{136}", "\u{137}", "\u{138}", "\u{139}", "\u{13a}", "\u{13b}", "\u{13c}", "\u{13d}", "\u{13e}", "\u{13f}", "\u{140}", "\u{141}",
  "\u{142}", "\u{a1}", "\u{a2}", "\u{a3}", "\u{a4}", "\u{a5}", "\u{a6}", "\u{a7}", "\u{a8}", "\u{a9}", "\u{aa}", "\u{ab}", "\u{ac}", "\u{143}", "\u{ae}", "\u{af}",
  "\u{b0}", "\u{b1}", "\u{b2}", "\u{b3}", "\u{b4}", "\u{b5}", "\u{b6}", "\u{b7}", "\u{b8}", "\u{b9}", "\u{ba}", "\u{bb}", "\u{bc}", "\u{bd}", "\u{be}", "\u{bf}",
  "\u{c0}", "\u{c1}", "\u{c2}", "\u{c3}", "\u{c4}", "\u{c5}", "\u{c6}", "\u{c7}", "\u{c8}", "\u{c9}", "\u{ca}", "\u{cb}", "\u{cc}", "\u{cd}", "\u{ce}", "\u{cf}",
  "\u{d0}", "\u{d1}", "\u{d2}", "\u{d3}", "\u{d4}", "\u{d5}", "\u{d6}", "\u{d7}", "\u{d8}", "\u{d9}", "\u{da}", "\u{db}", "\u{dc}", "\u{dd}", "\u{de}", "\u{df}",
  "\u{e0}", "\u{e1}", "\u{e2}", "\u{e3}", "\u{e4}", "\u{e5}", "\u{e6}", "\u{e7}", "\u{e8}", "\u{e9}", "\u{ea}", "\u{eb}", "\u{ec}", "\u{ed}", "\u{ee}", "\u{ef}",
  "\u{f0}", "\u{f1}", "\u{f2}", "\u{f3}", "\u{f4}", "\u{f5}", "\u{f6}", "\u{f7}", "\u{f8}", "\u{f9}", "\u{fa}", "\u{fb}", "\u{fc}", "\u{fd}", "\u{fe}", "\u{ff}",
]

pure uni_char_mask(cp: Int) -> Int {
  if cp < 0 or cp > 1114111 {
    return 0
  }
  if cp < 128 {
    return UNI_ASCII_MASKS[cp]
  }
  var lo = 0
  var hi = UNI_RANGE_STARTS.len()
  while lo < hi {
    let mid = (lo + hi) / 2
    if cp < UNI_RANGE_STARTS[mid] {
      hi = mid
    } else if cp > UNI_RANGE_ENDS[mid] {
      lo = mid + 1
    } else {
      return UNI_RANGE_MASKS[mid]
    }
  }
  0
}

pure uni_byte_of_char(cp: Int) -> Int {
  if cp >= 256 and cp <= 288 {
    return cp - 256
  }
  if cp >= 33 and cp <= 126 {
    return cp
  }
  if cp >= 289 and cp <= 322 {
    return cp - 289 + 127
  }
  if cp >= 161 and cp <= 172 {
    return cp
  }
  if cp == 323 {
    return 173
  }
  if cp >= 174 and cp <= 255 {
    return cp
  }
  -1
}

pure uni_byte_char(b: Int) -> Str {
  UNI_BYTE_CHARS[b]
}

pure uni_fold_letter(cp: Int) -> Int {
  if cp == 115 or cp == 83 or cp == 383 {
    115
  } else if cp == 116 or cp == 84 {
    116
  } else if cp == 114 or cp == 82 {
    114
  } else if cp == 101 or cp == 69 {
    101
  } else if cp == 118 or cp == 86 {
    118
  } else if cp == 109 or cp == 77 {
    109
  } else if cp == 108 or cp == 76 {
    108
  } else if cp == 100 or cp == 68 {
    100
  } else {
    0
  }
}
