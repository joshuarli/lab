use server
use tokenizer
use glimmer
use http_transport as http

let root = fs.open_root(p".")?

type Fixtures = {model: Str, chunk: Int, slots: Int, bodies: Map[Str, Str], scripts: Map[Str, List[List[Float]]]}

let tok = tokenizer.parse_tokenizer(root.read_text(p"tok-full.json")?)?
let cfg = glimmer.parse_config(root.read_text(p"mini-s.json")?)?
let quant = glimmer.parse_quant(root.read_text(p"mini-s.quant.json")?)?
let fixture_any = json.decode(root.read_text(p"http_fixtures.json")?)?
let fixtures = fixture_any.require(Fixtures)?

let doc_script = fixtures.scripts.get("doc")?
let stream_script = fixtures.scripts.get("stream-a")?
var scripts: Map[Str, List[List[Float]]] = map.empty()
scripts = scripts.set("r0", doc_script)
scripts = scripts.set("r1", stream_script)
scripts = scripts.set("r2", stream_script)
scripts = scripts.set("r3", stream_script)
let empty_weights: Map[Str, Tensor] = map.empty()
let srv = server.start_server(fixtures.model, tok, "fake", "cpu", cfg, quant, empty_weights,
                              scripts, fixtures.chunk, fixtures.slots)?
let listener = net.listen("127.0.0.1", 0)?
root.write(p"port", f"{listener.port}")?
root.close()?
let report = http.serve_listener(srv, listener, 4, 20000)?
print f"DONE chats={report.chats} steps={report.steps}"
