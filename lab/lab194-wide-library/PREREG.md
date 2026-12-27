# LAB-194 — complete the unsigned-wide helper family

## Scope and hypothesis (next extension, not yet implemented)

The next common compiler generation should accept and execute the entire
unchanged seven-function wide-unsigned helper family of `core/shuf.xsh`
without rewriting the donor functions or replacing them with fixture-specific
intrinsics. It should be possible with general composable source rules,
rather than a second mini-compiler or private shuf VM. The question is
whether the existing compiler can cross this complete useful library-family
boundary without losing independent semantic, type, checked-failure and
refusal contracts. This is not full shuf, a separately published library
file, a claim of complete XSH or native performance.

One source writer owns the convergence implementation. Do not begin edits
while LAB-186 is under qualification. Freeze that integration's actual
canonical compiler, product pins and all historical corpus manifests before
candidate work. This packet freezes only the donor, oracle, acceptance
cases and baseline observations; LAB-186's future revision must be pinned
separately. No speculative production, native or release changes.

## Measured scope and candidate ranking

The 4201fdd5 donor and current observed 12ec751e donor are byte-identical.
The selected seven functions are the contiguous region beginning
`pure parse_wide_integer` and ending before `# Records of` (3133 UTF-8 bytes,
SHA256 `276d07a9c9cf5b734b607a5a59462cf9332d8fdf925d81ad170f01e466e6cbac`),
with exact `WideDraw` and `WideSum` declarations. The exact source-family
closure covers decimal parsing to 64-bit limbs, comparison, modular
addition/subtraction, bit length, deterministic rejection drawing, and
decimal rendering. No external library calls; the regex and primitive
methods are real XSH builtins and not author-written alternate algorithms.

The initial input generator and 35-row manifest were frozen locally before
first actual execution (`make_cases.py`, `preregistered-cases.json`; manifest
SHA256 `596554313f66b859044c7712bdcdeadf1cbacd7816f4d2e7aae06c1d1788ff4f`).
This was a bounded census, not a published preregistration.
Four exact helpers already work in isolation. The actual full group refuses
at the optional-list declaration; decimal and draw each independently refuse
when placed in their actual transitive donor closure.

Two alternative source scopes were investigated after the initial choice:
WC's actual UTF-8 decode closure (existing width helpers plus decode)
requires additional Result destructuring, byte slicing, collect/yield
and string-list joins; one valid reference case, both routes, canonical
default refusal `frontend:condition:unsupported-scope`. TR's Count and
Run helpers (compare/add/subtract/total/contains/value_at with declaration
and ZERO) require nested nominal records, List[Run], constants, foreach and
indexing; one valid reference case both routes, canonical default refusal
`record-fields`. These two single-case alternative screens are not broad
coverage. Shuf is the smaller evidenced coherent increment: four of seven
function entry families already execute, and the closure does not demand
nested records, effectful host capabilities, collect, or full library
linking. No unsupported construct is assumed to be the only obstacle.

## Prospectively frozen next-extension tests and disproof

The separate `full-family-cases.json` (34 cases, SHA256
`a5a61ed45f5753affc2710f34406950120288ee304a50a501e0d201ca63edaf4`)
and `extension-controls.json` (four cases, SHA256
`a819ca31f96f728e6e824c85e953249432a9a38429ff476d50155667104f7e2a`)
were frozen before running their production reference and current compiler
baseline. They prepend every original function and both nominal declarations
to each individual entry wrapper, changing only the owned test wrappers.
The independent Python arbitrary-precision model derives limbs, modular
arithmetic, decimal expectations, bit lengths and exact draw value/position
from input bytes; no mini-compiler outputs are used as expectations.
Boolean assertions compare textual and nullable return values; the four
negative controls change expected literal outputs and must yield false,
preventing an always-true observer from satisfying those cases.

Admission requires the complete group in every one of the 38 wrappers.
All 38 must match their independently qualified production reference with
all four compiler execution modes (baseline/cert/banked/combined), exact
typed values, errors, virtual fuel, deterministic early refusal rules and
canonical Program validation, both default and forced XSH frames. Preserve
all 35 initial donor census cases, including the initially admitted 18,
and the 13 independent feature probes where relevant. Original valid
candidate holds remain explicitly classified; no removal of historical
1,567 cases/4,476 comparisons or original eleven explicit holds. No
unsupported-malformed input should gain partial executable Program; use
independent check-only negative controls for malformed type/argument/pipe
position and byte slice/parse failures, duplicate declarations, wrong
static result and mismatched schema, including adjacent valid forms.
Do not execute malformed IR. Keep prior source/IR authentication and
independent actual typed/slot/init audits.

Initial implementation sequence: first identify the precise prior
canonical parser/type/lowering gap on the post-LAB186 base for each
feature, then support bounded general optional value and Str behavior,
lexical typed method/argument normalization, exact regex match builtin
interop with source/argument semantics, generic pipe placeholder and tail
typed conditional only as actual donor and independent probes demand.
No pattern-specific decimal parser or fixed shuf payload. The alternative
two-argument range screen is an observed unsupported feature, but not
needed by the selected seven functions; do not implement merely because
it was screened.

Add at least one independently frozen invalid, boundary and positive
mutation witness for each adopted feature before candidate execution.
Measure preparation/IR size and allocation if justified by actual
attribution; this is a functionality boundary, not a speed study.
Reject or defer if any full-family valid case cannot be admitted and
executed exactly, if old semantics or independent validation regress,
or if the implementation relies on fixture names/inputs or modifies the
donor. A bounded gate may fail honestly; no unqualified product adoption.

## Budget and handoff

Cloud-only ordinary pinned runtime, no compiler core rebuild, no paid
model or sealed task access. One common compiler writer, independent
reviewer; ≤200 MB working files and ≤1 GB memory for this census.
Subsequent extension must independently qualify resource budget and
authority ownership. Handoff to LAB-118 after LAB-186 qualification.
