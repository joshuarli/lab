use src.contracts.object
use src.contracts.plan
use src.contracts.request
use src.elf.object as reader
use src.elf.lab72_direct_reader as direct
use src.resolve.symbols
use lab66_layout as columns
use lab79_resolution as projected

proc fence(label: Str) -> Result[Unit] {
  io.write_stderr(label + "\n")
  io.flush_stderr()?
  assert io.stdin_line()? == "go"
  Ok(())
}

proc print_boxed(value: plan.Resolution) -> Result[Unit] {
  for unit in value.objects {
    print (json.encode({name: unit.name, rows: unit.symbols.len()})?)
  }
  print (json.encode({sites: value.sites, imports: value.imports})?)
  Ok(())
}

proc print_column(value: projected.Resolution) -> Result[Unit] {
  for unit in value.objects {
    print (json.encode({name: unit.shell.name, rows: unit.fields.name.len()})?)
  }
  print (json.encode({sites: value.shell.sites, imports: value.shell.imports})?)
  Ok(())
}

assert args.len() == 65
let mode = args[0]
assert mode == "A" or mode == "D" or mode == "E" or mode == "F"
let imports: Map[Bool] = {"external": true}
fence("before")?
if mode == "A" or mode == "D" {
  var units: List[object.Object] = []
  for arg in args[1..] {
    let path = Path(arg)
    let data = path.read_bytes()?
    let unit = if mode == "A" { reader.parse(path.name(), data, request.Limits())? } else { direct.parse(path.name(), data, request.Limits())? }
    units += [unit]
  }
  let resolved = symbols.resolve(units, allow_multiple: true, imports: imports)?
  units = []
  fence("retained")?
  print_boxed(resolved)?
} else {
  var packed: List[columns.Packed] = []
  for arg in args[1..] {
    let path = Path(arg)
    packed += [direct.parse_direct(path.name(), path.read_bytes()?, request.Limits())?]
  }
  if mode == "E" {
    let resolved = projected.resolve(packed, allow_multiple: true, imports: imports)?
    packed = []
    fence("retained")?
    print_column(resolved)?
  } else {
    let resolved = projected.resolve_escaping(packed, allow_multiple: true, imports: imports)?
    packed = []
    fence("retained")?
    print_boxed(resolved)?
  }
}
