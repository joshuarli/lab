# LAB-13: Should XSH infer and check the set of errors a function can return?
Status: completed
Priority: P0
Effort: M

## Summary
XSH has typed errors but does not check them fully, and it forgets them when a
return type is left out. Decide two things: when `Err(...)` arms cover a known
error type, and whether inference should keep the exact set of errors instead of
widening to `Error`. Receiving project: XSH, by an RFC. This is a paper study;
it changes no code. It takes over "Naming a caught error" from the
[study queue](../studies.md#queue).

## Motivation
Joshua asked for this on 2026-12-26, after reading how Blood treats errors.

**Measured** with `xsht` `52c07face589`, 162 commits behind XSH master that day:

| Case | Result |
| --- | --- |
| A plain record as the error type, matched by field | Accepted |
| `Result[Int, Union[NetE, CacheE]]`, with `?` on a call of each family | Accepted |
| P1: a statement `match` that skips a variant | Accepted, no diagnostic |
| P2: a value `match` that lists every variant inside `Err(...)` | `check.match-value-exhaustive`, wants `Err(_)` |
| P2 rewritten as `Err(e) => match e { ... }` | Accepted |
| P3: a statement `match` that skips a whole family of a union | Accepted, no diagnostic |
| P4: a variant pattern on a union of families | `check.pattern-type` |
| P5: two families through `?`, return type left out | Type is `Result[Int, Error]` |

The programs are [below](#programs). A statement `match` that misses the error it
gets is not ignored at run time: the script stops. So P1 and P3 cost a late,
unplanned stop where the checker could have reported the gap.

**Agents.** Six of Luna's 35 failed first programs on `pre4` listed every
variant of the service's error and were rejected for the missing `else`
([count](../../lab/evidence/refresh/2026-12-25-second-model.md#first-errors-that-remain)).
That value was an `Error` of any family, so P2 is a related case, not the same
one. Six Ember programs confuse the same two things. On `pre5` no
error-handling cause stood out.

**Fleet.** A rough text count of `Result` signatures on one line, which includes
tests and is not a parse:

| Repository | Name a specific error | Say `Error` or leave it out |
| --- | ---: | ---: |
| xld `a18d27b6dd88` | 474 | 15 |
| xsqlite `f50f29c52918` | 1,153 | 890 |
| laputa `690f85279130` | 51 | 3,029 |
| usr `3b3bf1235e65` | 30 | 8,747 |

**Hypothesis, not known:** laputa and usr say `Error` because composition widens
to it. The other reading is that their callers do not need the detail.

**Blood** ([guide](https://github.com/anomalyco/blood/blob/dev/docs/guide/effects.md),
read 2026-12-27) declares failures in each signature and infers them only in
tests. A last arm that catches several error types can only raise them again.

## Design
- **Hypothesis and disproof.** Checked coverage finds real unhandled errors, and
  exact sets let callers handle errors better. Wrong if the newly rejected
  matches are all deliberate, or if callers would do the same with the exact set.
- **Scope.** Reuse `Result` and `Union`. The study may propose changed coverage
  rules, patterns on unions, and inference. Every proposal lists the rules and
  guide text it removes; one that only adds needs a stronger case.
- **Not in scope.**
  - A second failure channel such as `fails {...}`.
  - Failures that are not failures, such as "already current" or "needs
    approval". An `Err` runs `errdefer`, is tried again by `retry` and is hidden
    by `??`. Such outcomes belong in an enum returned as success.
  - Sets that are generic over a callback's errors. Reopen with a fleet program
    that needs them.
  - Resumable handlers, which XSH has
    [rejected](https://github.com/laputa-systems/xsh/blob/master/docs/DESIGN.md#leave-these-out).
- **Inputs.** Pin XSH master and the four repositories before starting, and run
  the programs below again: the measurements above are from an older checker.
- **Method.**
  1. **Coverage.** Write the exact rule for when `Err(...)` arms cover one
     family, a union, a record and `Error`. Then find every fleet `match` on a
     known error type that would newly fail, and mark each as a real gap or
     deliberate. Say what a deliberate one should write.
  2. **Inference.** Choose five programs from laputa and usr whose functions say
     `Error`, before looking at their error sets. Work out each set by hand,
     through at least two levels of calls, host operations included. Note its
     size and what the caller would do differently.
  3. **Rewrite** those five in the proposed form and compare them with the best
     XSH available today.
- **Must hold.** No check that catches a wrong program is relaxed. Cancellation
  stays visible to a reader of the handler. Public signatures stay explicit.
- **Budget and stops.** Paper only: no model calls and no prototype. Stop part 2
  after five programs. Part 1 can conclude without part 2.
- **Decision rule.** Confirm these limits on the registered page before looking
  at the first program.

  | Result | Leads to |
  | --- | --- |
  | Part 1 finds at least one real unhandled error, and the rule fits on one page | An XSH RFC for coverage |
  | Every newly failing match is deliberate | Reject for statements; decide P2 and P4 on their own |
  | At least two of the five callers would act differently, and no public set has more than five members | A prototype of inference as an experimental toolchain |
  | Anything else in part 2 | Keep widening to `Error`, and record why |

- **Deliverables.** The registered page in `lab/evidence/refresh/`, the rule, the
  list of affected matches, the five rewrites and a decision here.

### Programs
Put these declarations before each program and run `xsht check`.

```xsh
error NetE = Offline | Rejected(status: Int)
error CacheE = Miss(key: Str)

pure fetchit(x: Int) -> Result[Int, NetE] {
  return Err(NetE.Offline()) when x == 0
  Ok(x)
}

pure lookup(x: Int) -> Result[Int, CacheE] {
  return Err(CacheE.Miss(key: "k")) when x == 1
  Ok(x)
}

pure both(x: Int) -> Result[Int, Union[NetE, CacheE]] {
  let a = fetchit(x)?
  let b = lookup(a)?
  Ok(b)
}
```

P1:

```xsh
match fetchit(1) {
  Ok(v) => print $v
  Err(NetE.Offline) => print "offline"
}
```

P2:

```xsh
let label = match fetchit(1) {
  Ok(v) => f"{v}"
  Err(NetE.Offline) => "offline"
  Err(NetE.Rejected {status}) => f"{status}"
}
print $label
```

P3:

```xsh
match both(1) {
  Ok(v) => print $v
  Err(e is NetE) => print "net"
}
```

P4:

```xsh
match both(1) {
  Ok(v) => print $v
  Err(CacheE.Miss {key}) => print $key
}
```

P5:

```xsh
pure inferred(x: Int) {
  let a = fetchit(x)?
  let b = lookup(a)?
  Ok(b)
}
let r: Result[Int, Union[NetE, CacheE]] = inferred(1)
```

## Alternatives considered
- **Full failure rows now.** They add little while the checker does not check the
  sets it already has, and they cost guide text.
- **Only a better message** for the missing `else`. It may help agents with an
  `Error` value, but leaves P1 and P3 unreported until run time. Part 1 should
  still say whether the message should show the `else` to write.
- **Do nothing.** Right if both disproofs hold.

## Open questions
- Is P1 deliberate in XSH? The specification requires a `match` over one error
  family to be exhaustive, but does not count patterns inside `Err(...)`.
- How should host operations appear in a set, when they fail with a plain
  `Error` that carries a facet?

## Decision
**Refine** the independently justified P2/P4 pattern/diagnostic rules on paper;
**reject** the inference prototype under the registered threshold. Do not change
statement coverage on this evidence. See the [registered paper study and
receipts](../../lab/evidence/refresh/2026-12-27-lab13-failure-sets.md).

The 4201 published checker reproduced all five observations; a genuine P3
late failure and corrected P1 control are reproducible. Pin f23d8dd master
has identical relevant checker and SPEC source. The fleet lexical screen of
6,165 Result-shaped groups showed one deliberate missing-variant test trap,
not a verified production failure; it is not a complete typed inventory.
All five preregistered real callers' contracts reach open Error, and zero
would change handling with inferred sets. Public read_state's set is not
finite under the current host API. Keep widening, no prototype, no shipping
change. Reopen statement coverage on a checked complete inventory or a real
unintended fleet failure; reopen inference on at least two demonstrated changed
caller actions with finite sets. P2 and P4 can be considered as separate focused
RFC refinements preserving negative controls, pending owner decision. No model
calls or agent-gain claims.
