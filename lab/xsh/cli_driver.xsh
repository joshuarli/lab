##! Run each submitted CLI with a fresh working directory inside the offline judge.

type Case = {input: Str, argv: List[Str]}
for item in json.decode(args[0])?.require(List[Case])? {
  tempdir room {
    let source = fp"{room}/input file"
    let log = fp"{room}/run.log"
    source.write(item.input)
    log.write("stale\n")
    let argv = item.argv
    let out = cd (room) { run.capture --text xsh /task/solution.xsh -- @argv }?
    let files = fs.children(room)? |> map .name |> sort()
    print (json.encode([f"{out.status.exit_code()?}", out.stdout, out.stderr, source.read_text()?, log.read_text()?, files.join(",")])?)
  }
}
