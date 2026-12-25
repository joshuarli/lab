##! Byte-level BPE tokenizer policy over a synthetic fixture.

## A parsed synthetic BPE tokenizer fixture.
export type Tokenizer = {
  vocab: Map[Str, Int],
  by_id: Map[Int, Str],
  ranks: Map[Str, Int],
  specials: Map[Str, Int],
  special_ids: Set[Int],
}

type AddedToken = {id: Int, content: Str}
type TokenizerModel = {type: Str, vocab: Map[Str, Int], merges: List[List[Str]]}
type TokenizerFile = {added_tokens: List[AddedToken], model: TokenizerModel}

## Streaming detokenizer state; strips one leading space off the first segment.
export type Detok = {first: Bool}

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
    Ok(text) => Ok(text)
  }
}

proc rank_of(tok: Tokenizer, left: Str, right: Str) -> Int? {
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

## Encode text into token ids; recognizes added special tokens before BPE.
export proc encode(tok: Tokenizer, text: Str) -> Result[List[Int], Error] {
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

## Decode token ids back to text.
export proc decode(tok: Tokenizer, ids: List[Int]) -> Result[Str, Error] {
  var out = ""
  for id in ids {
    out += segment(tok, id)?
  }
  Ok(out)
}

## Streaming detokenizer: one token id, returning the next state and delta.
export proc detok_add(tok: Tokenizer, detok: Detok, id: Int) -> Result[DetokDelta, Error] {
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
