# Outcome: a small experimental language

A function succeeds with one value or transfers a named, typed outcome. Outcomes are not automatically failures.

```outcome
type Job = {id:Int, revision:Int};
outcome Work.Current alt Job;
outcome Work.Invalid fail Text;
fn choose(j:Job) -> Int {
  if j.revision < 0 { raise Work.Invalid("negative") } else {
    if j.revision == 0 { raise Work.Current(j) } else { j.revision+1 }
  }
}
fn currentAsRevision<r>(f:(Job)->Int !{r}, j:Job) -> Int {
  handle { f(j) } with { Work.Current(same) => { same.revision }; }
}
fn main() -> Int { currentAsRevision(choose,#{id:7,revision:0}) }
```

The result is integer 0. The inferred remaining row of main contains only Work.Invalid. Handling a named outcome removes it from the covered expression, not from a handler that raises it again.

## Values and expressions

- Types: Int (arbitrary precision), Text, Bool, Unit; lists [T]; records {field:T,...}; earlier type aliases.
- Values: 42, "text", true, false, unit, [1,2], empty<Int>, #{field:42}, record.field.
- Functions: fn name(x:Int) -> Int { x+1 }. Call earlier functions by name. A block is zero or more immutable let x=expr; bindings and one final expression.
- if cond { yes } else { no }; operators + - * == != < <= > >= ! && ||. Text + concatenates. && and || short-circuit.
- Higher-order: fun(x:Int)->Int { x+1 }; map(items,callback), fold(items,initial,callback), append(items,item), len(items). Collections and records are immutable. map and fold visit all items in order unless an outcome transfers control.

## Outcomes

Declare a unique qualified label with payload type and classification:
outcome Example.Name alt Int;
Use alt for benign alternatives, fail for failures, cancel for simulated cancellation values. raise Example.Name(payload) never produces a success value.

handle { expression } with { Example.Name(v) => { recovery }; }
The handler matches only that exact label. Its success type must agree with the original expression. Other labels propagate. No implicit retry. Evaluation is left-to-right; the first transferred outcome stops subsequent arguments or collection elements.

Callbacks specify a closed upper bound !{Example.Name} (empty !{}) or a bare inferred row variable !{r}. Declare <r> on the enclosing function. Repeated variables collect the union of actual callback rows. Handlers subtract exact labels. Static rows may conservatively include outcomes on branches not taken; a callback with an open row cannot satisfy a closed bound by guessing.

## Scope

ensure { expression } onfail { note("failure") } always { note("exit") }
The optional onfail runs only on an escaping fail outcome, then always runs. Both return Unit and have empty outcome rows. Alternatives, simulated cancellation and success run only always. note records a synthetic trace.

This prototype is finite, in-memory only: no recursion, forward references, mutation, arbitrary type polymorphism, real host actions, asynchronous execution or real cancellation. Diagnostic rejection precedes evaluation. A successful run yields a value or one tagged outcome, its conservative inferred row and the ordered note trace.
