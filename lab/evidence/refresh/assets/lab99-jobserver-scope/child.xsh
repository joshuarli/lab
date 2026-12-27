##! Owned disposable child; no external service.
let role = args[0]
let root = Path(args[1])
if role == "reader" {
  let pool = root / "pool"
  let token = root / "token"
  run /bin/dd if=$pool of=$token bs=1 count=1 2> /dev/null ?
  assert token.read_text()? == "+"
  (root / "reader-ready").write("read")?
  for _ in range(1200) {
    if (root / "reader-release").exists()? {
      (root / "reader-done").write("done")?
      exit 0
    }
    time.sleep(10ms)?
  }
  error.fail("reader gate expired")?
} else if role == "peer" or role == "sibling" {
  (root / f"{role}-ready").write("ready")?
  time.sleep(12s)?
  (root / f"{role}-late").write("late")?
  error.fail("owned child gate expired")?
} else if role == "failure" {
  assert (root / "peer-ready").exists()?
  exit 7
} else {
  error.fail("unknown fixture role")?
}
