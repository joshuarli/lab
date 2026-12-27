pure f000(x: Int) -> Int {
  var v: Int = x
  v = v + 1
  v
}

pure run(seed: Int) -> Int {
  var v: Int = seed
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v = f000(v)
  v
}

print (json.encode([run(-31), run(0), run(1), run(17), run(1000)])?)
