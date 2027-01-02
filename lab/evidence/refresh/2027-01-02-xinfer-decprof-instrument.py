"""Rewrite the worktree's generation.xsh with timing probes for the decprof harness.

usage: python3 instrument.py    (run from the worktree root; writes .work/tmp/decprof/generation.xsh)
"""
from pathlib import Path
src = Path('xinfer/generation.xsh').read_text()

def rep(old, new):
    global src
    assert src.count(old) >= 1, old[:80]
    src = src.replace(old, new, 1)

rep("""  let n = tokens.len()
  if n == 0 {
    return Err(error.failure("token-empty"))
  }
  if cache.layers.len() != cfg.num_hidden_layers {""",
"""  let _pt0 = time.now()
  let n = tokens.len()
  if n == 0 {
    return Err(error.failure("token-empty"))
  }
  if cache.layers.len() != cfg.num_hidden_layers {""")

rep("""  let final_w = glimmer.must_get(weights, "language_model.model.norm.weight")?
""",
"""  let _pt1 = time.now()
  let final_w = glimmer.must_get(weights, "language_model.model.norm.weight")?
""")

rep("""  let last32 = glimmer.act_f32(last)?
  let am = tensor.argmax(last32, -1)?
  tensor.eval(am)?
  let argmax = tensor.read_u32(am)?.get(0)?
  tensor.eval(last32)?
  let values = tensor.read_f32(last32)?
""",
"""  let last32 = glimmer.act_f32(last)?
  let _pt2 = time.now()
  let am = tensor.argmax(last32, -1)?
  tensor.eval(am)?
  let argmax = tensor.read_u32(am)?.get(0)?
  tensor.eval(last32)?
  let values = tensor.read_f32(last32)?
  let _pt3 = time.now()
  if n == 1 {
    print --flush ("BUILD n=1 total_ms=" + f"{(_pt2 - _pt0).float()}" + " graph_ms=" + f"{(_pt1 - _pt0).float()}" + " tail_ms=" + f"{(_pt2 - _pt1).float()}" + " evalread_ms=" + f"{(_pt3 - _pt2).float()}")
  }
""")
Path('.work/tmp/decprof/generation.xsh').write_text(src)
print("instrumented")
