##! Asks one xsht about every program in the mistake corpus: what it reports, and whether its exact repairs are enough.
##!
##! usage: xsh replay.xsh XSHT OUT [--against FILE] [--jobs N]
##!
##! Only the checker reads the programs. Nothing here runs one.

enum Author: Str { Ember = "ember", Glimmer = "glimmer", Neutrino = "neutrino", Luna = "luna", Sol = "sol" }

enum Outcome: Str { Accepted = "accepted", Repaired = "repaired", Rejected = "rejected" }

enum Severity: Str { Problem = "error", Warning = "warning", Info = "info", Note = "note" }

type Case = {name: Str, task: Str, author: Author}

type Report = {code: Str, severity: Severity, helps: List[Str], notes: List[Str]}

type Finding = {code: Str, explained: Bool}

type Answer = {name: Str, result: Outcome, errors: List[Finding]}

const EXACT = [
  "parse.detached-else",
  "parse.dollar-name",
  "parse.match-guard",
  "parse.not-prefix",
  "parse.quoted-field-label",
  "parse.try-expression",
  "parse.unsupported-boolean-operator",
  "check.ambiguous-grouping",
  "check.mixed-logical",
  "check.redundant-parens",
  "check.removed-abort",
  "check.removed-fs-function",
  "check.removed-set-function",
  "lint.prefer-in",
]

proc errors(xsht: Path, main: Path) [fs, process, error] -> Result[List[Finding], Error] {
  let ran = run.capture --text $xsht check --format json $main
  let code = ran.status.exit_code()?
  return Ok([]) when code == 0
  guard code == 2 else {
    fail f"{xsht} check exited {code} on {main}: {ran.stderr.trim()}"
  }
  let reports = [json.decode(line)?.require(Report)? for line in ran.stdout.lines()]
  let found = [
    Finding(report.code, ! report.helps.is_empty() or ! report.notes.is_empty())
    for report in reports
    if report.severity in [Problem, Warning]
  ]
  guard ! found.is_empty() else {
    fail f"{xsht} check exited 2 on {main} without reporting why"
  }
  Ok(found)
}

proc answer(corpus: Path, xsht: Path, repairs: Str, case: Case) -> Result[Answer, Error] {
  tempdir room {
    let main = fp"{room}/main.xsh"
    let service = fp"{corpus}/modules/{case.task}.txt"
    if service.exists() {
      fp"{room}/svc.xsh".write(service.read_text()?)
    }

    main.write(fp"{corpus}/programs/{case.name}.accepted.txt".read_text()?)
    let broken = errors(xsht, main)?
    guard broken.is_empty() else {
      fail f"{case.name}: the accepted program is rejected with {broken[0].code}"
    }
    main.write(fp"{corpus}/programs/{case.name}.submitted.txt".read_text()?)
    let found = errors(xsht, main)?
    return Ok(Answer(case.name, .Accepted, [])) when found.is_empty()
    let repair = run.capture --text $xsht lint --fix --only $repairs $main
    let code = repair.status.exit_code()?
    guard code in [0, 2] else {
      fail f"{case.name}: {xsht} lint --fix exited {code}: {repair.stderr.trim()}"
    }
    let result = if errors(xsht, main)?.is_empty() { Repaired } else { Rejected }
    Answer(name: case.name, result:, errors: found)
  }
}

pure describe(found: Answer) -> Str {
  var codes = []
  for error in found.errors {
    let shown = if error.explained { error.code } else { f"{error.code}(bare)" }
    if shown not in codes {
      codes += [shown]
    }
  }

  f"{found.result} {codes.join(" ")}".trim()
}

cli main(xsht: Path, out: Path, against: List[Path] = [], jobs = 8) {
  let corpus = process.script_path()?.resolve()?.parent()
  let checker = path.absolute(xsht)?
  let listing = run.capture --text $checker lint --list
  guard listing.status.exit_code()? == 0 else {
    fail f"{checker} lint --list failed: {listing.stderr.trim()}"
  }
  let known = [line.fields()[0] for line in listing.stdout.lines() if ! line.trim().is_empty()]
  let repairs = [code for code in EXACT if code in known].join(",")
  guard ! repairs.is_empty() else {
    fail f"{checker} lint --list names none of the exact repairs"
  }
  let cases = json.read(fp"{corpus}/cases.json")?.require(List[Case])?
  let answers = cases |> par-map(jobs:) { |case| answer(corpus, checker, repairs, case)? }
  out.write([json.encode(found)? + "\n" for found in answers].join(""))
  for author in [Ember, Glimmer, Neutrino, Luna, Sol] {
    let wrote = [case.name for case in cases if case.author == author]
    let mine = [found for found in answers if found.name in wrote]
    let accepted = mine |> where .result == Accepted |> count()
    let repaired = mine |> where .result == Repaired |> count()
    let silent = mine |> where ! .errors.is_empty() and ! .errors[0].explained |> count()
    print f"{author}: {mine.len()} programs, {accepted} accepted, {repaired} accepted after exact repair, {silent} whose first error is bare"
  }

  for earlier in against {
    let before = [json.decode(line)?.require(Answer)? for line in earlier.read_lines()?]
    for old in before {
      for new in answers {
        if new.name == old.name and new != old {
          print f"{new.name}: {describe(old)} -> {describe(new)}"
        }
      }
    }
  }
}
