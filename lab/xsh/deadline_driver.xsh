##! Verify a supervisor returned after the child and its worker stopped.

type Trial = {script: Str, argv: List[Str]}
for item in json.decode(args[0])?.require(List[Trial])? {
  tempdir room {
    let logs = fp"{room}/gate logs"
    logs.mkdir()
    let stdout = fp"{logs}/check.out"
    let stderr = fp"{logs}/check.err"
    stdout.write("stale")
    stderr.write("stale")
    let script = fp"{room}/test child"
    script.write(item.script)
    let argv = item.argv
    let clock = time.monotonic()?
    let out = cd (room) { run.capture --text xsh /task/solution.xsh -- "gate logs" @argv }?
    let elapsed = time.monotonic()? - clock
    let pid_file = fp"{room}/worker.pid"
    let worker = pid_file.exists()?
    var running = false
    if worker {
      let pid = pid_file.read_text()?.trim() as Int
      running = (process.list()? |> where .pid == pid and .status != "Z" |> count()) > 0
    }
    let names = fs.walk(room, hidden: true, gitignore: false)? |> where .path != room |> map .path.relative_to(room).display() |> sort()
    let starts = fp"{room}/starts".read_text()?
    print (json.encode({status: out.status.exit_code()?, stdout: out.stdout, stderr: out.stderr, child_out: stdout.read_text()?,
      child_err: stderr.read_text()?, starts, running, script: script.read_text()?, names,
      deadline: !worker or (elapsed >= 900000000 and elapsed < 6000000000)})?)
  }
}
