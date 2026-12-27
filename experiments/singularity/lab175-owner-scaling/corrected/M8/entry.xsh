use mods.m000
use mods.m001
use mods.m002
use mods.m003
use mods.m004
use mods.m005
use mods.m006
use mods.m007

pure run_value(seed: Int) -> Int {
  var v: Int = seed
  v = m000.f000(v)
  v = m000.f001(v)
  v = m000.f002(v)
  v = m000.f003(v)
  v = m001.f004(v)
  v = m001.f005(v)
  v = m001.f006(v)
  v = m001.f007(v)
  v = m002.f008(v)
  v = m002.f009(v)
  v = m002.f010(v)
  v = m002.f011(v)
  v = m003.f012(v)
  v = m003.f013(v)
  v = m003.f014(v)
  v = m003.f015(v)
  v = m004.f016(v)
  v = m004.f017(v)
  v = m004.f018(v)
  v = m004.f019(v)
  v = m005.f020(v)
  v = m005.f021(v)
  v = m005.f022(v)
  v = m005.f023(v)
  v = m006.f024(v)
  v = m006.f025(v)
  v = m006.f026(v)
  v = m006.f027(v)
  v = m007.f028(v)
  v = m007.f029(v)
  v = m007.f030(v)
  v = m007.f031(v)
  v
}

let result = [run_value(-31), run_value(0), run_value(1), run_value(17), run_value(1000)]
print (json.encode(result)?)
