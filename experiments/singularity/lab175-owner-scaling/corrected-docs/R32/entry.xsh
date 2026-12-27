pure f000(x: Int) -> Int {
  var v: Int = x
  v = v + 1
  v
}

pure run_value(seed: Int) -> Int {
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

let result = [run_value(-31), run_value(0), run_value(1), run_value(17), run_value(1000)]
print (json.encode(result)?)
