use src.contracts.object
use src.contracts.plan
use src.contracts.request
use src.contracts.failure
use src.contracts.abi
use src.elf.object as reader
use src.elf.lab72_direct_reader as direct
use src.resolve.symbols
use lab66_layout as columns
use lab79_resolution as projected

let imports: Map[Bool] = {"external": true}
pure check(boxed: List[object.Object], packed: List[columns.Packed], imports: Map[Bool]) -> Bool {
  if [columns.restore(unit) for unit in packed] != boxed { return false }
  for demangle in [false,true] {
    if symbols.duplicates(boxed,demangle_enabled: demangle) != projected.duplicates(packed,demangle_enabled: demangle) { return false }
    for multiple in [false,true] {
      let want = symbols.resolve(boxed,allow_multiple: multiple,imports: imports,demangle_enabled: demangle)
      let got = projected.resolve_escaping(packed,allow_multiple: multiple,imports: imports,demangle_enabled: demangle)
      if want != got { return false }
      let exact = projected.resolve(packed,allow_multiple: multiple,imports: imports,demangle_enabled: demangle)
      if let Ok(result) = exact {
        if !result.shell.objects.is_empty() or result.objects != packed or columns.restore(result.objects[0]) != boxed[0] { return false }
      }
    }
  }
  true
}

pure symbol(name: Str, place: object.Place, bind: Int = 1, suffix: Str = "") -> object.Symbol {
  object.Symbol(name: name, place: place, value: 0, size: 0, bind: bind, kind: 0, visibility: 0, suffix: suffix)
}
let template = object.Object(name: "first", machine: request.Amd64, sections: [], symbols: [], first_global: 1, relocations: [])
let at = object.InSection(1)
let another = object.InSection(2)
let first = {...template, symbols: [
  symbol("local",at),
  symbol("foo",at,bind: abi.STB_WEAK),
  symbol("version",at), symbol("version",at,suffix: "@@V"),
  symbol("single@V",at),
  symbol("undefined",object.Undefined),symbol("common",object.Common),
  symbol("sameplace",at),symbol("sameplace",at),
  symbol("dup",at),symbol("cross",at),symbol("cross",another)]}
let second = {...template, name: "second", first_global: 0, symbols: [
  symbol("foo",at),symbol("version",at,bind: abi.STB_WEAK),symbol("dup",at),symbol("dup",another)]}
let third = {...template,name: "third",first_global: 0,symbols: [symbol("foo",at,bind: abi.STB_WEAK),symbol("dup",at)]}
let boxed_fixture = [first,second,third]
let packed_fixture = [columns.transpose(unit) for unit in boxed_fixture]
assert check(boxed_fixture,packed_fixture,imports)
let result = projected.resolve(packed_fixture,allow_multiple: true,imports: imports,demangle_enabled: false)?
assert result.shell.sites.get("foo") == Ok(plan.Site(object: 1, symbol: 0))
assert result.shell.sites.get("version") == Ok(plan.Site(object: 0, symbol: 3))
assert result.shell.sites.get("single@V") == Ok(plan.Site(object: 0, symbol: 4))
assert result.shell.sites.get("sameplace") == Ok(plan.Site(object: 0, symbol: 7))
assert result.shell.sites.get("dup") == Ok(plan.Site(object: 0, symbol: 9))
assert result.shell.sites.get("cross") == Ok(plan.Site(object: 0, symbol: 10))
assert "local" not in result.shell.sites and "undefined" not in result.shell.sites and "common" not in result.shell.sites
let expected = ["duplicate symbol: first: first: cross","duplicate symbol: second: first: dup","duplicate symbol: second: first: dup","duplicate symbol: third: first: dup"]
assert projected.duplicates(packed_fixture,demangle_enabled: false) == expected
assert projected.resolve_escaping(packed_fixture,demangle_enabled: false) == Err(failure.LinkError.Report(lines: expected))
var changed = packed_fixture
changed[0].fields.name[2] = "changed"
assert changed[0].fields.name[2] == "changed"
assert result.objects[0].fields.name[2] == "version" and projected.restore(result).objects == boxed_fixture
assert projected.restore(result).imports == imports
print "typed version/weak/common/local/duplicate-order/alias fixture exact"

var boxed: List[object.Object] = []
var packed: List[columns.Packed] = []
var count = 0
for arg in args {
  let path = Path(arg)
  let data = path.read_bytes()?
  let a = reader.parse(path.name(),data,request.Limits())?
  let e = direct.parse_direct(path.name(),data,request.Limits())?
  assert columns.restore(e) == a
  count += a.symbols.len()
  boxed += [a]
  packed += [e]
  print path.name()
}
assert boxed.len() == 64 and count == 19850
assert check(boxed,packed,imports)
let resolved = symbols.resolve(boxed,allow_multiple: true,imports: imports)?
let duplicates = symbols.duplicates(boxed,demangle_enabled: false)
let strict = symbols.resolve(boxed,allow_multiple: false,imports: imports,demangle_enabled: false)
print (json.encode({objects: boxed.len(), rows: count, sites: resolved.sites.len(), duplicate_lines: duplicates.len(), strict_failed: strict is Err(_)})?)
