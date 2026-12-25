# Writing XSH

XSH is a checked scripting language. `xsht check main.xsh` type-checks the whole program;
`xsh main.xsh -- ARGS...` checks and runs it. A check error exits 2 and a runtime failure
exits 3. Look up signatures with `xsht api method:Path.write_atomic`, `xsht api api:fs.walk`
or `xsht api search:WORDS`.

## Values

- `let` is immutable, `var` reassignable. Annotate parameters, empty collections and
  optionals: `var seen: List[Str] = []`, `var counts: Map[Int] = {}` (keys are `Str`),
  `var cursor: Str? = null`.
- Types: `Str Int Float Bool Duration Path Bytes List[T] Map[V] T?` and records. Name a record
  type before using it in another: `type Row = {name: Str, size: Int}`, then `List[Row]`.
  Build one with `Row(name: "a", size: 1)` or `{name: n, size: 1}`; `{name, size}` puns locals.
- Nothing converts implicitly: `"8" as Int` converts or fails, `text.parse_int() ?? 0` falls back.
  Format a number with `f"{n}"`; `n.float()` gives a `Float`.
- Booleans combine with `and`, `or` and prefix `!`, never `&&` or `||`: `if !done and n > 0`.
  Mixing needs parentheses: `a or (b and c)`. `not` appears only in `x not in xs`.
- `Str` has `byte_len()` and `count_chars()`, lists have `len()`. `"." in name` tests a
  substring; `s[0..1]` slices, and `s[0]` is refused. Count with
  `for i in range(n)`; `xs[1..3]` slices.
- Strings use double quotes. `f"{expr}"` interpolates, plain `"..."` never does. Lists and
  records need `xs.join(",")` or `json.encode(v)?`. `print` takes a literal, an f-string or a
  parenthesized expression, `print (n + 1)`, never a bare name; `eprint` is the same for
  standard error.
- Paths: `p"/etc/hosts"`, `fp"{dir}/{name}"`, `dir / name`. Methods: `read_text()`, `lines()`,
  `write(text)`, `write_atomic(text)`, `exists()`, `is_dir()`, `name()`, `parent()`, `remove()`,
  `relative_to(base)`, `display()`. Those that touch the disk return `Result`, predicates too: `if file.exists()? { ... }`.
- An enum value is a leading dot where the type is known: `collision: .Replace`.
- A module's name used for a value, such as `path`, hides that module.

## Results and errors

What can fail returns `Result[T]`. `expr?` unwraps it or returns the error to the caller; at top
level it stops the script. `expr ?? fallback` recovers. `guard let v = r else { continue }`
binds it. `match r { Ok(v) => ..., Err(e) => ... }` handles both. `try run ...` turns a failed
command into a `Result`; a call that can fail returns one without `try`. A `Result` that is a
statement of its own fails the function; discard a value with `let _ = f()?`.
Optionals: `x ?? d`, and `if x != null { ... }` narrows `x`.

Declare errors as `error FetchError = Busy | Gone(url: Str)`, make one with
`FetchError.Busy("message")` or `FetchError.Gone(url: u)`, give it back with
`return Err(FetchError.Busy("message"))`, match `Err(FetchError.Busy {..})`; `fail` takes only text; an imported family is qualified,
`Err(stock.StockError.Timeout {..})`. `return` works only in a function. A script ends with
`exit 4`, also `exit 4 unless ok`; in a function `return when done`. An error is no text:
print `error.message`.

## What goes wrong most

These habits from other languages stop a program, most of them before it runs:

- **A lookup never gives null.** `m.get(k)`, `xs.get(i)` and `text.parse_int()` give a
  `Result`: write `m.get(k) ?? 0`, or `let old = m.get(k) ?? null` and then
  `if old != null { ... }`. Test a key with `k in m`; `m[k]` reads one that exists.
- **A map loop binds `key` and `value`.** Rename them with
  `for {key: name, value: port} in ports`, never `for {name, port} in ports`.
- **Labels are bare**: `{debug: 0, "a-b": 1}`. Quote only what is not an identifier.
  `{[name]: 1}` computes a label.
- **A `match` on an error needs a last arm**: `else => ...`, or `Err(e) => ...` after
  `Err(FetchError.Busy {..})`. The checker does not ask for it, but a failure of another family,
  such as a missing file, then stops the script. An error has `.message` and no `.kind`.
- `text.replace("a", with: "b")` names its second argument.
- `as` converts only from `Str`; an `Any` needs `.require(Int)?`.
- An option takes an expression: `--timeout=limit`, not `--timeout=$limit`.
- Stages take a list or stream, so `m.values() |> all { . }`. For distinct items write
  `unique-by .`; there is no `unique()`.
- `retry`, `match`, `type`, `use`, `when`, `with` and `args` cannot name a value.
  `Command`, `Status`, `Record`, `Digest`, `Path`, `Error` and `Result` cannot name a type.
- A line goes on after an operator or inside brackets, never after `=`. `else` stands on the
  line of the `}` before it.
- A function that uses `fail` returns `Result[T]`.
- A raw string has no escapes. With a quote inside, use three: `rx"""^"[a-z]*"$"""`.

## Functions

`pure f(x: Int) -> Int { ... }` cannot touch the host; `proc` can. The last expression is the
value, and a `proc` with a value returns `Result[T]`. A script reads `args: List[Str]`, or
declares them: `cli main(dir: Path, keep: Int = 3, dry_run = false) { ... }` parses
`[--keep N] [--dry-run] DIR` and exits 2 on bad input. A file that calls
`stock.lookup(x)` starts with `use stock`. Functions and types are declared only at the top level.

## External data

Decoded JSON is `Any`: `json.decode(text)?.require(List[Row])?` or
`json.read(path)?.require(Config)?` validates it. Extra fields are allowed;
`.require_exact` refuses them. `json.encode(v)?` writes compact JSON with sorted keys.

## Processes

There is no shell: a value is one argument, never split. Splice a list with `@argv` after
`let argv = job.argv`. Bind a run to a name before using it.

| Form | Result |
|---|---|
| `run cmd ...` | statement; fails on a nonzero exit |
| `run.status cmd ...` | `Status` for any exit |
| `run.text cmd ...` | stdout as `Str`; fails on a nonzero exit |
| `run.capture --text cmd ...` | `{status, stdout, stderr}` for any exit |

The mode comes first: `run.capture --text --timeout=limit cmd`. Read `out.status.ok` and `out.status.exit_code()?`. Options come first:
`run.text --timeout=2s --accept=[0, 1] grep -c x $file`; a timeout is `ProcessError.Timeout`.
Scopes: `cd (dir) { ... }`, `env ({KEY: "v"}) { ... }`, `tempdir dir { ... }`. Used as a value, a
scope gives a `Result`. Prefer the standard library to an external program.

## Collections

`|>` pipes a list or stream through stages into a `List`: `where .size > 1`, `map .name`,
`sort()`, `sort-by(desc: true) .date`, `take(n)`, `drop(n)`, `unique-by .id`, `count()`,
`sum()`, `all { .ok }`, `any { . > 8 }`, `group-by .kind`, `fold(init) { |acc, x| ... }`,
`par-map(jobs: 3) { |x| ... }` in input order. A block reads its item as `.` or names it,
`{ |row| ... }`. Also `[x.id for x in xs if x.ok]`, `x in xs`, `xs += [y]`, `m[k] = v`, and
`for {key, value} in m` in key order.

## Files, cleanup, retries

`fs.children(dir)?` lists one directory as records with `name`, `path`, `kind` (`"file"`,
`"dir"`, `"symlink"`) and `size`. `fs.walk(root, gitignore: false, hidden: true)?` walks a tree
without following links. `path.write_atomic(text)` replaces a file by renaming a temporary one.
`fs.open_root(dir)?` confines names that come from outside to one directory.

`defer { ... }` runs when its block exits. `retry [100ms, 200ms] on (FetchError.Busy {..} |
FetchError.Gone {..}) { fetch()? }` makes at most three attempts and gives a `Result`.

## Example

```xsh
type Host = {name: Str, port: Int}

pure label(host: Host) -> Str {
  f"{host.name}:{host.port}"
}

let raw = json.decode("""[{"name": "web", "port": 80}, {"name": "db", "port": "5432"}]""")?
match raw.require(List[Host]) {
  Ok(hosts) => print f"{hosts.len()} hosts"
  Err(error) => print f"rejected: {error.message}"
}

tempdir dir {
  let file = fp"{dir}/hosts.txt"
  file.write_atomic("web 80\nmail 25\n\ndb 5432\n")
  let hosts: List[Host] = collect {
    for line in file.lines()? {
      let fields = line.fields()
      yield Host(name: fields[0], port: fields[1] as Int) when fields.len() == 2
    }
  }

  let labels = [label(h) for h in hosts |> sort-by .port]
  let listed = run.text printf "%s\n" @labels
  print (listed.trim())
  print (json.encode(hosts |> where .port < 1000 |> map .name)?)
}
```

```text
rejected: schema check failed at $[1].port: expected Int, found Str
mail:25
web:80
db:5432
["web","mail"]
```
