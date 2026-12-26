use tokenizer

type TextCase = {name: Str, text: Str}
type Vectors = {
  texts: List[TextCase],
  encode: List[List[Int]],
  segment_ids: List[Int],
  segment: List[Str],
  decode_cases: List[List[Int]],
  decode: List[Str],
  detok_cases: List[List[Int]],
  detok: List[List[Str]],
}

proc emit(name: Str, value: Any) -> Result[Unit, Error] {
  print (name + " " + json.encode(value)?)
}

let root = fs.open_root(p".")?
let text = root.read_text(p"tokenizer.json")?
let t0 = time.now()
let tok = tokenizer.parse_glimmer_tokenizer(text)?
let t1 = time.now()
print f"time load {t1 - t0}"
let vectors = json.decode(root.read_text(p"glimmer_tokenizer_vectors.json")?)?.require(Vectors)?

for i in range(vectors.texts.len()) {
  let case = vectors.texts.get(i)?
  let ta = time.now()
  let ids = tokenizer.encode(tok, case.text)?
  let tb = time.now()
  print f"time encode {tb - ta}"
  emit("encode." + f"{i}", ids)?
}
for i in range(vectors.segment_ids.len()) {
  let id = vectors.segment_ids.get(i)?
  emit("segment." + f"{i}", tokenizer.segment(tok, id)?)?
}
for i in range(vectors.decode_cases.len()) {
  let ids = vectors.decode_cases.get(i)?
  emit("decode." + f"{i}", tokenizer.decode(tok, ids)?)?
}
for i in range(vectors.detok_cases.len()) {
  let ids = vectors.detok_cases.get(i)?
  var detok = tokenizer.Detok(first: true)
  var deltas: List[Str] = []
  for id in ids {
    let step = tokenizer.detok_add(tok, detok, id)?
    detok = step.detok
    deltas += [step.text]
  }
  let fin = tokenizer.detok_finalize(tok, detok)?
  deltas += [fin.text]
  emit("detok." + f"{i}", deltas)?
}
