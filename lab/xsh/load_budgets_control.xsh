##! Reference control for validating a release budget.

## The validated limits and source file.
export type ReleaseBudgets = {path: Path, targets: Map[Map[Any]]}
type Document = {schema_version: Int, targets: Map[Map[Any]]}

## Preserve limits for the supported targets.
export proc load_budgets(source: Path) -> Result[ReleaseBudgets, Error] {
  let doc = json.read(source)?.require(Document)?
  if doc.schema_version != 1 { fail "wrong schema version" }
  for name in doc.targets.keys() {
    if name not in ["aarch64-apple-darwin", "x86_64-unknown-linux-musl", "aarch64-unknown-linux-musl"] {
      fail "unknown target"
    }
  }
  Ok(ReleaseBudgets(source, doc.targets))
}
