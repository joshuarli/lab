# Outcome: compositional typed stored transfers

A function returns an ordinary value or transfers one named typed payload. Classification is caller data, not attached to the label.

```
outcome Work.Current Int;
fn choose(n){if n==0 {raise Work.Current(n)} else {n*1}}
fn collect(f,xs){map(xs,fun(x){capture(fun(){f(x)})})}
fn replay(c){resume(c)}
fn main(){
 let values=collect(choose,[0,2]);
 map(values,fun(c){handle {replay(c)} with {Work.Current(v)=>{v+1};}})
}
```

main returns [1,2]. capture invokes its zero-argument thunk exactly once, stores success or exact label/payload, with no outward transfer from that invocation. resume returns saved value or retransfers saved label/payload, without re-execution. A transfer while acquiring the thunk itself escapes normally.

- Types: Int (arbitrary precision), Text, Bool, Unit; [T], {field:T,...}; concrete type aliases; Captured[T,!{Domain.Name}] is an immutable tagged sum. A closed latent row lists exact possible transfers; bare !{r} names an inferred shared row with <r> declared at function scope. Ordinary success type must agree; payload types remain attached to labels. No forged records.
- Values: 4, "text", true, false, unit, [1,2], empty<Int>, #{field:4}, record.field. Captured values may be stored, compared, returned and passed through ordinary generic identity. resume inside an exact handler inspects/reclassifies. Captured type is inferred on ordinary generic callbacks: a returned captured/list/record type retains the same latent row variable; actual callback substitution specializes it.
- fn name(x){expression}; optional x:Int or -> Int. Immutable let then final expression; if c {yes} else {no}; + - * == != < <= > >= ! && ||. Text + concatenates. Annotate ambiguous plus or unknown record projection. Ordinary top-level rank1 inference, no recursive or higher-rank functions or polymorphic locals.
- fun(x){x*2}; map(items,f), fold(items,initial,f), append(items,item), len(items). Ordered immutable collection evaluation stops on escaping transfer. Contextual lambda typing uses collection item and fold accumulator. Collect all results using capture; later replay stops on first saved transfer unless handled.
- Explicit list, append and branch joins of same ordinary captured success type use union of possible latent labels, including fixed nested immutable shape. A wider declared Captured parameter accepts only provable inclusion; never narrow by guessing. Ordinary generic equality remains exact outside these joins and captured bounds. No existential escape or arbitrary row/shape inference.
- outcome Domain.Name Type; unique qualified label. raise Domain.Name(payload) has no success. handle {expr} with {Domain.Name(v)=>{recovery};} consumes exactly that label; reraises/new transfers escape. Ordinary successful branch types agree. Callback (Int)->Int !{Domain.Name} optional closed upper bound; <r> names a bare shared variable. Symbolic handler contributions conditioned on matching label possibility, not dynamic proof. Finite formula limits reject rather than silently drop outcomes.
- Pure scope policy needs no special cleanup form. Capture the action once, call a total Unit cleanup callback with empty outcome row, then resume the saved value or transfer. A closed bound can admit all known labels for policy inspection while the body's exact inferred row is retained. Example for declared Work.Current and Work.Stop labels with Int successful values:
  `fn scope<r>(body:()->Int !{r}, close:(Captured[Int,!{Work.Current,Work.Stop}])->Unit !{}) {let saved=capture(body);let done=close(saved);resume(saved)}`. Inspect saved data via handle and resume inside close. note appends synthetic trace. No replay of the body. This recipe is valid only in the finite pure calculus; real fatal exits, interrupt and resource unwinding are not modeled.

In-memory finite pure programs only; no host or real cancellation, mutation, concurrency or external services. Reports expose value or exact label/payload, static row and ordered note trace.
