# Width-compatible record spread: permanent parity controls

**Actual bounded ordinary interpreter reference PASS; native
qualification HOLD.** This is an evidence proposal for XSH #1752,
not a production fix or native compiler test. The original exact
contextual-literal probe is retained as checker refusal, not erased.

Current integrated source reviewed at XSH master
1d3be5fb4bbb28651498f63d8051705808154d62. The separate actual pinned
released product is XSH 4201fdd5ccafb958839a81aa25558a671ed31d9c; its
xsh SHA256 starts 67754c13, xsht starts 07bf3fba (full controller
pins in archive). Both ordinary/forced-frame modes use that product,
not a freshly compiled native target.

## Source evidence (not observed native failure)

After #1752, translator blob 1ed5d52beaf07b06b42d71025e9d6696d83d0ef3
lines447–460 learns output shape from known base fields; lines1353–1365
emits only names in that shape. Runtime914a955a lines249–254 creates
exact N fields. Shape.field lines258–266 already falls back to name
lookup, so output-order positioning itself is not the concern.
Width-compatible fits at translator72–85 and whole-boxed argument and
return boundaries at runtime109–117,206–217 do not erase extras.
Interpreter indexed_run62d65802 lines206–250 appends/replaces every
actual base field (Record/Module, RecordVec, Stats, StatsBlob), then
finishes the record at1991–2006. Thus hidden field omission in generated
shape reconstruction is a concrete source concern, not an independently
observed native comparison failure. Current reader7109e92b explicitly
refuses a second spread and a spread after an explicit field.

## Actual reference

Earlier exact reference source/width.xsh preserves a wider argument
passed via an unannotated local, also widening and type-changing known
field overrides. Earlier duplicate-fault.xsh stops at first overwritten
division before later replacement. Both routes passed.

First *new* prospective fixture b5834447 used inline wider literal
arguments/return under contextual narrow schema. First checker rc2:
seven check.schema-field diagnostics, one check.spread-not-record and
one check.type-mismatch; stopped as preregistered before any runtime.
Raw original SHA256 c30f34554438af38554a3a2921bc9130d70553fe8cd67c37cba9995daaea00ab.
Separate frozen successor uses unannotated locals with unchanged
values and exact expected mapping, no contextual constructor guess.

Successor: ten checker rc0 and ten actual runtime observations, five
sources × two routes, all raw route pairs identical. Original raw
SHA256 2e2f27bbb4f318f79c701378333c4b8fc126b1a9b98edae906368278aa6ca936,
independent exact read-only audit passed.

Ordinary case stdout in order (each line is actual JSON):

~~~json
{"a":3,"b":3,"extra":[1,2],"z":"雪"}
{"a":"雪","b":4,"extra":[1,2],"z":"new"}
{"a":3,"b":3,"left":"雪"}
{"a":0,"b":3,"right":[1,2]}
{"a":7,"hidden":11}
~~~

Distinct expected division faults, rc3 and empty stdout in both routes:
- n=0 base expression, 34:18–34:24;
- n=1 first overwritten value, 39:32–39:44;
- n=2 second overwritten value, 39:49–39:61.

Ordinary multiple and late spreads valid, actual exact both routes:

~~~json
{"a":9,"x":2,"y":6,"z":7}
{"a":1,"x":2}
~~~

## Permanent owner integration proposal

Archive includes draft/native-lex-test-only.patch against exact
master source. It appends the exact validated four case roots (and
helpers) to existing experiments/native-lex/cases.xsh and adds two
test-only refusal expectations to main.rs, with renamed f root and
unchanged body derived from ordinary valid witnesses. It does not
change runtime/translator/compiler/generated artifact. Not applied,
built, or yet verified as integrated source. Owner must refresh active
#1754–#1756 or newer overlapping source, recheck current exact
ordinary source, regenerate generated_cases.rs from actual native-lex
translate-cases, and establish native-lex compare with zero root
refusals and exact generated artifact freshness. Existing run_case
compares whole returned values, error payloads/spans/tracebacks and
the fixed matrix of Int/Str inputs; do not compare only known fields.

Separately use correctness-only XSH_NATIVE_TEST_DISPATCH=1
and confirm positive root index/name actually installed and entered
through integrated native boundary (runtime lines158,191–209,367–368).
Direct compare invokes generated Native entries, but does not on
its own prove installed application boundary/dispatch. No absent
or fallback root counted. Ordinary multi/late forms remain ordinary
valid; native translator explicitly refuses them until separately
supported by owner. Verify absence from native dispatched set.
Do not instrument performance with witness flag.

Safe source-only direction: preserve complete boxed base and evaluate
every explicit source expression left-to-right to owned temporaries;
then share interpreter's actual append-or-replace/held/final-order
logic, rather than static Shape reconstruction. Keep declared type
for validity/known-field access, never conflate declared type with
exact runtime shape. If actual supported representation/provenance
or spans cannot be preserved, explicitly refuse instead. No fix code
or unqualified native result is proposed here.

No native build, dispatch, latency, production edit, PR or release.
Owner review and actual native gates are required.
