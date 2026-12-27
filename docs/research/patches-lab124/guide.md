# Outcome: inferred pure expressions

A function returns one ordinary value or transfers one typed outcome. A benign alternative is not a failure. Use explicit named handlers.

```
type Job = {key:Text, revision:Int};
outcome Work.Current alt Job;
outcome Work.Invalid fail Text;
fn choose(j:Job) {
  if j.revision < 0 { raise Work.Invalid(j.key) } else {
    if j.revision == 0 { raise Work.Current(j) } else { j.revision+1 }
  }
}
fn acceptCurrent(f,j) {
  handle { f(j) } with { Work.Current(old) => { old.revision }; }
}
fn main() { acceptCurrent(choose,#{key:"a",revision:0}) }
```

main succeeds with 0; its remaining inferred row is Work.Invalid.

- Types: Int (arbitrary precision), Text, Bool, Unit, [T], {field:T,...}; named concrete type aliases. Values: 4, "text", true, false, unit, [1,2], empty<Int>, #{field:4}, record.field.
- Declare earlier functions with fn name(x){expression}; optional x:Int or -> Int. A block has zero or more immutable let name=expression; bindings and one final expression. if c {yes} else {no}. Operators + - * == != < <= > >= ! && ||. Text + concatenates. Annotate one operand of ambiguous + and record shape before projecting an unknown record.
- Inference generalizes ordinary first-order type variables at top-level nonrecursive functions. fn id(x){x} works across types; fn apply(f,x){f(x)} infers callback argument and success types, and its outcome row. Callback shapes are first-order. No higher-rank functions, recursive types or polymorphic local bindings.
- Lambdas fun(x){x*2}; map(items,f), fold(items,initial,f), append(items,item), len(items). Lists visit in order, stop at the first transferred outcome. Function arguments and record fields evaluate left-to-right; Boolean &&/|| short-circuit.
- Declare unique qualified outcome Label.Name alt Type; or fail or cancel. raise Label.Name(payload) transfers control, with no ordinary value. The compiler infers each function's conservative row from actual syntax; a callback argument propagates its own row, not a broad error.
- handle { expr } with { Label.Name(v) => { recovery }; } consumes only that name; a re-raise in the handler escapes. Other names propagate. Branches and handlers must agree on ordinary success type. Optional explicit callback annotations (Int)->Int !{Label.Name} bound admitted outcomes; !{} is empty; <r> and !{r} name a shared row.
- ensure { expr } onfail { note("failure") } always { note("exit") }: optional failure-only cleanup, then always. Both return Unit with empty outcome rows. Alternative, simulated cancellation and success run only always. note appends trace data.

No recursion, real IO, mutation, real cancellation, asynchronous execution, or general effect polymorphism. Ambiguous or higher-rank constraints reject before execution. Results include the value/label with payload, inferred row, and ordered synthetic notes.
