# Outcome: compositional typed stored transfers

A function returns an ordinary value or transfers one named typed payload. Classification is caller data, not attached to the label.

```
outcome Work.Current Int;
fn choose(n){if n==0 {raise Work.Current(n)} else {n*1}}
fn collect(f,xs){map(xs,fun(x){capture(fun(){f(x)})})}
fn replay(c){resume(c)}
fn main(){
 let values=collect(choose,[0,2]);
 map(values,fun(c){case c with {success(v)=>{v};Work.Current(v)=>{v+1};}})
}
```

main returns [1,2]. capture invokes its zero-argument thunk exactly once, stores success or exact label/payload, with no outward transfer from that invocation. resume returns saved value or retransfers saved label/payload, without re-execution. A transfer while acquiring the thunk itself escapes normally.

- Types: Int (arbitrary precision), Text, Bool, Unit; [T], {field:T,...}; concrete type aliases; Captured[T,!{Domain.Name}] is an immutable tagged sum. A closed latent row lists exact possible transfers; bare !{r} names an inferred shared row with <r> declared at function scope. Ordinary success type must agree; payload types remain attached to labels. No forged records.
- Values: 4, "text", true, false, unit, [1,2], empty<Int>, #{field:4}, record.field. Captured values may be stored, compared, returned and passed through ordinary generic identity. case inspects/reclassifies a saved value directly. Captured type is inferred on ordinary generic callbacks: a returned captured/list/record type retains the same latent row variable; actual callback substitution specializes it.
- fn name(x){expression}; optional x:Int or -> Int. Immutable let then final expression; if c {yes} else {no}; + - * == != < <= > >= ! && ||. Text + concatenates. Annotate ambiguous plus or unknown record projection. Ordinary top-level rank1 inference, no recursive or higher-rank functions or polymorphic locals.
- fun(x){x*2}; map(items,f), fold(items,initial,f), append(items,item), len(items). Ordered immutable collection evaluation stops on escaping transfer. Contextual lambda typing uses collection item and fold accumulator. Collect all results using capture; later replay stops on first saved transfer unless case consumes it.
- Explicit list, append and branch joins of same ordinary captured success type use union of possible latent labels, including fixed nested immutable shape. A wider declared Captured parameter accepts only provable inclusion; never narrow by guessing. Ordinary generic equality remains exact outside these joins and captured bounds. No existential escape or arbitrary row/shape inference.
- outcome Domain.Name Type; unique qualified label. raise Domain.Name(payload) has no success. case c with {success(v)=>{v};Domain.Name(p)=>{recovery};otherwise;} selects exactly one saved variant. success binds ordinary value; each label binds its own payload. otherwise; retransfers unmatched saved outcome unchanged; omit only if all latent labels covered. Duplicate, absent and missing arms reject. To consume a direct expression, case capture(fun(){expr}) with arms. Branch success types agree; reraises/new transfers escape. Callback (Int)->Int !{Domain.Name} optional closed upper bound; <r> names a bare shared variable. Symbolic label-arm contributions conditioned on matching label possibility, not dynamic proof. Finite formula limits reject rather than silently drop outcomes.
- ensure {expr} always {cleanup}, total Unit and empty outcome row. Selective cleanup through captured case, note, re-raise; selector arm on Label available. note appends synthetic trace. Capturing observes body/cleanup once; replay never repeats them.

In-memory finite pure programs only; no host or real cancellation, mutation, concurrency or external services. Reports expose value or exact label/payload, static row and ordered note trace.
