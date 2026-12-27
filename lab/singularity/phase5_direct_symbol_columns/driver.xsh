use src.contracts.object
use src.contracts.request
use src.elf.object as reader
use src.elf.lab72_direct_reader as direct
use src.resolve.lab66_original_select as original
use lab66_layout as columns

assert args.len() == 65
let mode = args[0]
assert mode == "A" or mode == "B" or mode == "D"
io.write_stderr("before\n")
io.flush_stderr()?
assert io.stdin_line()? == "go"
var boxed: List[object.Object] = []
var packed: List[columns.Packed] = []
for arg in args[1..] {
  let path = Path(arg)
  if mode == "D" {
    packed += [direct.parse_direct(path.name(),path.read_bytes()?,request.Limits())?]
  } else {
    let unit = reader.parse(path.name(),path.read_bytes()?,request.Limits())?
    if mode == "A" { boxed += [unit] } else { packed += [columns.transpose(unit)] }
  }
}
io.write_stderr("retained\n")
io.flush_stderr()?
assert io.stdin_line()? == "go"
if mode == "A" {
  for unit in boxed {
    print (json.encode({name: unit.name, rows: unit.symbols.len(), names: original.lab66_defined(unit)})?)
  }
} else {
  for unit in packed {
    print (json.encode({name: unit.shell.name, rows: unit.fields.name.len(), names: columns.defined_names(unit)})?)
  }
}
