# LAB205 unchanged WC decoder Stage3 census result

Prospective registration: draft #237 at `31d8effd1f7ffd320ed0866d7f4ebc705d4bdd26`. Ran the frozen controller once. All eight current Stage3/driver Git blob identities, frozen case/controller local SHA and both official product binary checks matched before the first child. Exactly two serial host children, compile-only; zero target Program executions. No source changes, retries, production claim or performance measurement.

| Owned case | Input hex | Previously published LAB205 expectations (clean / marked) | Common compiler normal and forced |
| --- | --- | --- | --- |
| empty | empty | empty / empty | refused: frontend:condition:unsupported-scope |
| valid-mixed | 41c2a2e282acf09f988058 | A¢€😀X / A¢€😀X | refused: frontend:condition:unsupported-scope |
| invalid-between | 41e28242 | AB / AXXB | refused: frontend:condition:unsupported-scope |

Actual both routes returned status 0 for the census driver; no stderr, guard did not trigger (sampled lowest available memory 4,542,092 / 4,527,620 KiB). Both stdout byte-identical 436B, SHA256 `63bcc1888490efe387e8cb7cff1cb382d0e77e4c93b2e830cf2ca0f2ef1c8b31`. Every refused Program is canonical empty (functions, schemas, observer); no partial output or executable instructions. [Raw receipts](receipts.json) SHA256 `534f897af019f486e0cebedaae9b79d9a2cbf6e763b6983d8619d715781843c1`. Independent readback decoded all records / SHA and exact route bytes. This confirms the first recorded refusal category, consistent with the static `if let Ok(text) = data.utf8()` entry-condition hypothesis. The categorical reason does **not** independently observe each later dependency in the source map.

**Disposition:** bounded baseline census PASS; complete unchanged closure remains unsupported by Stage3. Preserve the [dependency map and scoped qualification handoff](PREREG.md) for the sole common compiler writer. Do not treat these three identical early refusals as three semantic test passes, as an exhaustive list of separately observed blockers, or as permission to execute generated targets. LAB205 #236 actual 339×2 published reference values are unchanged; prospective candidate evaluation and semantic/fuel gates remain outstanding.
