use pipeline

let source = fp"{args[0]}".read_text()?
let program = pipeline.compile(source)
if args.len() == 2 and args[1] == "--ir" {
  print ${json.encode(program)?}
  exit 0
}
if !program.admitted {
  eprint f"refused:{program.reason}"
  exit 2
}
let result = pipeline.execute(program)
if !result.ok {
  eprint f"vm:{result.error}"
  exit 3
}
if result.value.kind == "Bool" { print $result.value.boolean } else { print $result.value.integer }
