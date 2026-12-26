##! Measures one command inside the lab and prints a TSV row.
##! Usage (inside the lab): xsh /perf/floor.xsh -- LABEL TARGET ARGV0 [ARG...]
##! TARGET is the executable, ARGV0 the process name, and the rest its arguments.

type Measurement = {wall_ms: Int, user_ms: Int, system_ms: Int, max_rss_bytes: Int, exit_code: Int}

proc measure(target: Str, argv: List[Str], work: Path) -> Result[Measurement] {
  let out_log = work / "floor.stdout"
  let err_log = work / "floor.stderr"
  let command = process.command_argv(target, argv, cwd: work, stdout: out_log, stderr: err_log)
  let measured = time.measure(command)?
  let usage = measured.status.usage()?
  Measurement(
    wall_ms: measured.wall_ns / 1000000,
    user_ms: measured.user_ns / 1000000,
    system_ms: measured.system_ns / 1000000,
    max_rss_bytes: usage.max_rss_bytes,
    exit_code: measured.status.exit_code() ?? 255,
  )
}

proc main() {
  let argv = args
  if argv.len() < 3 { fail "usage: floor.xsh -- LABEL TARGET ARGV0 [ARG...]" }
  let label = argv[0]
  let target = argv[1]
  var rest: List[Str] = [argv[2]]
  for index in range(3, argv.len()) { rest += [argv[index]] }
  let work = p"/tmp/floor"
  work.mkdir(parents: true)?
  let m = measure(target, rest, work)?
  print f"floor\t{label}\texit={m.exit_code}\twall_ms={m.wall_ms}\tuser_ms={m.user_ms}\tsystem_ms={m.system_ms}\tmax_rss_bytes={m.max_rss_bytes}"
}

main()
