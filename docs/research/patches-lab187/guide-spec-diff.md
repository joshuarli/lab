# Source-only proposed wording (not implemented)

Generated Guide exact master blob d1cfffbb; {"bytes":13204,"words":2041} → {"bytes":13315,"words":2055}. Replace exactly:

```text
Decoded JSON has type `Any`. Validate it before use: `json.read(path)?.require(Config)?` or
`json.decode(text)?.require(List[Row])?`.
```

with

```text
Decoded JSON has type `Any`. Validate it before use: `(json.read(path)?).require(Config)?` or
`(json.decode(text)?).require(List[Row])?`.
```

Also replace exactly:

```text
`if x != null { ... }` narrows `x`.
```

with

```text
`if x != null { ... }` narrows `x`. Access one nullable hop with `x?.field`,
`x?.method(...)`, or `x?[i]`; unwrap a `Result` explicitly first.
```

Both guide changes are counted. No teaching claim.

SPEC6.7 exact current {"bytes":1777,"words":270} → candidate {"bytes":771,"words":106}; complete proposed replacement below. This is a design arm only; generic mixed wrapper capability would require migration and cannot be implicitly preserved by wording. No production change.

### 6.7 Optional chaining

`a?.field`, `a?.method(...)`, `a?[i]`, and `a?[x..y]` guard one nullable hop.
The receiver must be Optional and evaluates once. When it is `null` the whole
operation is `null` and its arguments are not evaluated; otherwise the ordinary
operation runs and its result is made optional. Guard each hop:
`config?.server?.host?.trim()`. A method returning `Result[T, E]` yields
`Result[T, E]?`; handle the layers separately, as in
`(text?.parse_int() ?? Ok(0))?`.

For an ordinary value use ordinary access; for a Result use explicit
propagation, `(load()?).trim()` or `(list()?)[0]`. For a Result holding an
Optional use both, `(find()?)?.trim()`. Ordinary field read and ordinary
method implicit Result propagation rules elsewhere are unchanged.

