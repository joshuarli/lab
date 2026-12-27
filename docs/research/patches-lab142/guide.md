# Outcome: conditional typed transfers

A function returns one ordinary value or transfers one typed label with payload. No global failure or cancellation classification is attached.

```
outcome Work.Current Int;
fn choose(n){if n==0 {raise Work.Current(n)} else {n*1}}
fn selective(f,n){
  ensure {
    handle {f(n)} with {Work.Current(v)=>{let ran=note("selected");raise Work.Current(v)};}
  } always {note("exit")}
}
fn passive(f,n){ensure {f(n)} always {note("exit")}}
fn main(){selective(choose,0)}
```

main transfers Work.Current(0) with notes selected, exit. passive transfers the same label and payload with exit only. Caller policy is not outcome identity.

- Types: Int (arbitrary precision), Text, Bool, Unit; [T], {field:T,...}; concrete type aliases. Values: 4, "text", true, false, unit, [1,2], empty<Int>, #{field:4}, record.field.
- fn name(x){expression}; optional x:Int or -> Int. A block contains immutable let name=expression; bindings, then final expression. if c {yes} else {no}. Operators + - * == != < <= > >= ! && ||. Text + concatenates. Annotate ambiguous + and unknown record shape before projection.
- Nonrecursive top-level functions infer ordinary first-order variables and callback shape. fn id(x){x} works across types; fn apply(f,x){f(x)} propagates the callback row. No polymorphic local bindings, recursive types, higher-rank functions or callback returns.
- fun(x){x*2}; map(items,f), fold(items,initial,f), append(items,item), len(items). Collections immutable; traversal, argument and record field evaluation in order, stopping on first transfer. && and || short-circuit.
- outcome Domain.Name Type; declares one unique qualified typed label. raise Domain.Name(payload) has no successful value. Static rows are conservative: callback label memberships remain symbolic until exact substitution. Arm rows contribute only if the body row may contain the matching label; this is not a runtime path proof.
- handle {expr} with {Domain.Name(v)=>{recovery};} consumes that exact label. Unhandled labels and handler re-raises escape. Alternatives map to ordinary recovery values; translate to another label or return explicit classification data if desired. Ordinary result types of successful branches must agree. Optional callback bound (Int)->Int !{Domain.Name}; !{} empty; <r> and !{r} name a shared row.
- ensure {expr} always {cleanup} runs cleanup on all exits. For selective cleanup before always, put exact handlers inside ensure; each selected handler runs total cleanup then re-raises its original label/payload. A separate arm is needed for each name. always returns Unit with empty row. Re-raise of the same label preserves the original possible membership; complex symbolic rows may be refused if bounded formula limits are exceeded. note appends synthetic trace data.

Only finite in-memory pure programs with a fixed declared label universe; no real host, network, cancellation, mutation or concurrent execution. Reports contain success value or label and payload, inferred row and note trace. A report's class is caller-defined data, never an implicit global effect.
