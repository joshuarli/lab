# Outcome: typed transfers and stored outcomes

A function returns one value or transfers one named typed payload. No global failure classification.

```
outcome Work.Current Int;
fn choose(n){if n==0 {raise Work.Current(n)} else {n*1}}
fn main(){
  let saved=capture(fun(){choose(0)});
  handle {resume(saved)} with {Work.Current(v)=>{v+1};}
}
```

main returns 1. capture invokes a zero-argument thunk exactly once and stores success or its exact transferred label/payload. It does not transfer that result outward. resume returns the stored ordinary value or raises the stored label/payload, with its original closed possible row. No re-execution or implicit retry.

- Types: Int (arbitrary precision), Text, Bool, Unit; [T], {field:T,...}; concrete type aliases; Captured[T,!{Domain.Name}] stores ordinary T or the listed exact typed transfer variants. !{} is empty. Captured rows must be closed, equal when combined; no implicit widening. Do not forge a record as Captured.
- Values: 4, "text", true, false, unit, [1,2], empty<Int>, #{field:4}, record.field. Captured is an immutable first-order tagged sum; may be stored in records/lists, returned, compared and passed through ordinary generic identity. Use resume within an exact handler to inspect, recover or explicitly retransmit. No tag-string or dummy payload fields required.
- fn name(x){expression}; optional x:Int or -> Int. Immutable let bindings and final expression. if c {yes} else {no}; + - * == != < <= > >= ! && ||; Text + concatenates. Annotate ambiguous plus and unknown record shape before projection. Ordinary top-level rank1 inference, no recursion/higher rank/polymorphic locals.
- fun(x){x*2}; map(items,f), fold(items,initial,f), append(items,item), len(items). Collections immutable and evaluated in order, stopping on escaping transfer. To collect all outcomes use map(items,fun(x){capture(fun(){f(x)})}) with a closed callback row. capture evaluates only its thunk's invocation; a transfer while constructing the thunk still escapes normally. For resume annotate unknown captured parameter type.
- outcome Domain.Name Type; unique qualified label. raise Domain.Name(payload) has no ordinary success. handle {expr} with {Domain.Name(v)=>{recovery};} consumes exact label; reraised/new labels escape. Success types must agree. Optional callback bound (Int)->Int !{Domain.Name}; !{} empty; <r> and !{r} name shared row. Static rows conservative; arm contributions conditional on symbolic possible label, not dynamic proof; complex formulas may be refused.
- ensure {expr} always {cleanup} runs total Unit cleanup on every exit; in core use exact handler with note then same re-raise for selected cleanup before always. Selector arm optionally supports on Domain.Name {cleanup}. note appends synthetic trace. Capturing a thunk observes its cleanup once; resume does not run original visit/cleanup again.

Finite in-memory pure programs only; no external host, mutation, real cancellation, asynchronous execution or arbitrary open captured row inference. Reports expose exact ordinary value or transferred label/payload, static row and synthetic note trace. Classifications are caller report data when needed.
