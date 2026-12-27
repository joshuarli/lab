use mods.m000

pure run_value(seed: Int) -> Int {
  var v: Int = seed
  v = m000.f000(v)
  v = m000.f001(v)
  v = m000.f002(v)
  v = m000.f003(v)
  v = m000.f004(v)
  v = m000.f005(v)
  v = m000.f006(v)
  v = m000.f007(v)
  v = m000.f008(v)
  v = m000.f009(v)
  v = m000.f010(v)
  v = m000.f011(v)
  v = m000.f012(v)
  v = m000.f013(v)
  v = m000.f014(v)
  v = m000.f015(v)
  v = m000.f016(v)
  v = m000.f017(v)
  v = m000.f018(v)
  v = m000.f019(v)
  v = m000.f020(v)
  v = m000.f021(v)
  v = m000.f022(v)
  v = m000.f023(v)
  v = m000.f024(v)
  v = m000.f025(v)
  v = m000.f026(v)
  v = m000.f027(v)
  v = m000.f028(v)
  v = m000.f029(v)
  v = m000.f030(v)
  v = m000.f031(v)
  v
}

let result = [run_value(-31), run_value(0), run_value(1), run_value(17), run_value(1000)]
print (json.encode(result)?)
