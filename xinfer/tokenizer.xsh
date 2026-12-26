##! Byte-level BPE tokenizer policy for synthetic fixtures and the pinned Glimmer tokenizer.

use glimmer_unicode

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
  let c1 = glimmer_unicode.fold_letter(cps[at + 1])
  if c1 == 115 or c1 == 116 or c1 == 109 or c1 == 100 {
    return 2
  }
  if c1 == 114 or c1 == 118 {
    if at + 2 < n and glimmer_unicode.fold_letter(cps[at + 2]) == 101 {
      return 3
    }
    return 0
  }
  if c1 == 108 {
    if at + 2 < n and glimmer_unicode.fold_letter(cps[at + 2]) == 108 {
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
  while k < n and masks[k].bit_and(glimmer_unicode.BIT_S1) != 0 {
    k += 1
  }
  var t = k
  if t >= n {
    t = n - 1
  }
  while t >= start and masks[t].bit_and(glimmer_unicode.BIT_S2) == 0 {
    t -= 1
  }
  if t < start {
    return -1
  }
  var e = t
  while e < n and masks[e].bit_and(glimmer_unicode.BIT_S2) != 0 {
    e += 1
  }
  e + glimmer_contraction_len(cps, e)
}

pure glimmer_match_b(cps: List[Int], masks: List[Int], start: Int, n: Int) -> Int {
  if start >= n or masks[start].bit_and(glimmer_unicode.BIT_S1) == 0 {
    return -1
  }
  var e = start
  while e < n and masks[e].bit_and(glimmer_unicode.BIT_S1) != 0 {
    e += 1
  }
  while e < n and masks[e].bit_and(glimmer_unicode.BIT_S2) != 0 {
    e += 1
  }
  e + glimmer_contraction_len(cps, e)
}

pure glimmer_match(cps: List[Int], masks: List[Int], pos: Int) -> Int {
  let n = cps.len()
  let m0 = masks[pos]
  let prefix_ok = m0.bit_and(glimmer_unicode.BIT_L + glimmer_unicode.BIT_N + glimmer_unicode.BIT_NEWLINE) == 0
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
  if m0.bit_and(glimmer_unicode.BIT_N) != 0 {
    var e = pos + 1
    if e < n and masks[e].bit_and(glimmer_unicode.BIT_N) != 0 {
      e += 1
    }
    if e < n and masks[e].bit_and(glimmer_unicode.BIT_N) != 0 {
      e += 1
    }
    return e
  }
  let punct_bits = glimmer_unicode.BIT_W + glimmer_unicode.BIT_L + glimmer_unicode.BIT_N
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
  if m0.bit_and(glimmer_unicode.BIT_W) != 0 {
    var k = pos
    while k < n and masks[k].bit_and(glimmer_unicode.BIT_W) != 0 {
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
      parts += [glimmer_unicode.byte_char(cp)]
    } else if cp < 2048 {
      parts += [glimmer_unicode.byte_char(192 + cp / 64), glimmer_unicode.byte_char(128 + cp % 64)]
    } else if cp < 65536 {
      parts += [glimmer_unicode.byte_char(224 + cp / 4096),
                glimmer_unicode.byte_char(128 + (cp / 64) % 64),
                glimmer_unicode.byte_char(128 + cp % 64)]
    } else {
      parts += [glimmer_unicode.byte_char(240 + cp / 262144),
                glimmer_unicode.byte_char(128 + (cp / 4096) % 64),
                glimmer_unicode.byte_char(128 + (cp / 64) % 64),
                glimmer_unicode.byte_char(128 + cp % 64)]
    }
  }
  parts.join("")
}

pure glimmer_encode_chunk(tok: Tokenizer, chunk: Str) -> Result[List[Int], Error] {
  let cps = [ch.ord() ?? 0 for ch in chunk]
  let masks = [glimmer_unicode.char_mask(cp) for cp in cps]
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
    let b = glimmer_unicode.byte_of_char(cp)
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
    let b = glimmer_unicode.byte_of_char(cp)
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
    and glimmer_unicode.byte_of_char(raw.ord() ?? -1) == 32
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
