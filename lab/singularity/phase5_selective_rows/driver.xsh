use src.contracts.object
use src.contracts.plan
use src.contracts.request
use src.elf.lab72_direct_reader as reader
use src.linker.versioning
use lab66_layout as columns
use lab79_resolution as projected
use lab87_e as fields
use lab87_g as selective

proc fence(label: Str) -> Result[Unit] {
  io.write_stderr(label + "\n")
  io.flush_stderr()?
  assert io.stdin_line()? == "go"
  Ok(())
}

proc final_boxed(value: plan.Resolution, applied: versioning.Applied) -> Result[Unit] {
  for unit in value.objects {
    print (json.encode({name: unit.name, rows: unit.symbols.len()})?)
  }
  print (json.encode({sites: value.sites, imports: value.imports, applied: applied})?)
  Ok(())
}

proc final_packed(value: projected.Resolution, applied: versioning.Applied) -> Result[Unit] {
  for unit in value.objects {
    print (json.encode({name: unit.shell.name, rows: unit.fields.name.len()})?)
  }
  print (json.encode({sites: value.shell.sites, imports: value.shell.imports, applied: applied})?)
  Ok(())
}

assert args.len() == 65
let mode = args[0]
assert mode == "F" or mode == "E" or mode == "G"
let imports: Map[Bool] = {external: true}
let wanted = request.Request(inputs: [], limits: request.Limits(), output: "out", output_kind: request.Static)
let sources = versioning.Sources(scripts: [], lists: [])
fence("before")?
var packed: List[columns.Packed] = []
for arg in args[1..] {
  let path = Path(arg)
  packed += [reader.parse_direct(path.name(),path.read_bytes()?,request.Limits())?]
}
if mode == "F" {
  let resolved = projected.resolve_escaping(packed,allow_multiple: true,imports: imports)?
  packed = []
  let applied = versioning.apply(resolved.objects,resolved.sites,[],wanted,sources)?
  fence("retained")?
  final_boxed(resolved,applied)?
} else {
  let resolved = projected.resolve(packed,allow_multiple: true,imports: imports)?
  packed = []
  let applied = if mode == "E" {
    fields.apply(resolved.objects,resolved.shell.sites,[],wanted,sources)?
  } else {
    selective.apply(resolved.objects,resolved.shell.sites,[],wanted,sources)?
  }
  fence("retained")?
  final_packed(resolved,applied)?
}
