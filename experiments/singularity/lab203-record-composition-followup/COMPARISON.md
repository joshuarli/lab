# LAB203 follow-up: existing XSH already covers the fixed-shape example

[Original LAB203 evidence (#230)](https://github.com/joshuarli/lab/pull/230)
remains partial. Its explicit incumbent's output observer was refused at
parse time, not its record composition; no original incumbent ran. This
separately preregistered follow-up, with preserved original inputs and
oracle, corrected only that observer in both frozen variants. The original
result and failed receipts remain unchanged.

Pinned actual XSH 1e120b4f4ded33c6279bcdfa881cb00241e5298c admitted **both**
the named-typed and the strongest existing one-leading inferred comparators.
Both checkers exited 0. Four actual executions (each comparator, default
and forced-frame) exited 0, produced two complete typed exact result rows
each, with empty stderr. All four stdout files are byte-identical, 2520B,
SHA256 dfeb99d531ab1d510a13b21075c0a2caa1b99575d2407a29b64531e5f294cf8d.
Two frozen local staged revisions and actual archived bytes independently
supply the values; the typed exact equality oracle checks every field.

| Existing comparator, same fixed-shape contract | Explicit typed | One-leading inferred |
|---|---:|---:|
| Additional output schema declarations (Staged/Combined) | 2 | 0 |
| Members explicitly repeated in those output declarations | 7+11 | 0 |
| Named field assignments in two composition bodies | 7+11 | 3+4 |
| Leading spread expressions | 0 | 1+1 |
| stage/attach definitions and application sites | 2 / 2 | 2 / 2 |
| Actual exact result rows, both routes | 4 | 4 |

The strongest existing-XSH witness requires **no explicit output schema
or output type annotation** for these two stage/attach functions; existing
inference and one leading spread suffice to preserve the actual prior row
and provide named incoming values. That corrects the earlier apparent
comparator blockage without introducing syntax or language support.
The numbers are syntactic field occurrences, not runtime copies,
allocation, production authoring cost, or agent success rates.

The detached finite model's different claim is reusable inference of
two independent exact rows and a disjointness obligation through compose
and forward across varying shapes, without enumerating either input's
labels. The existing leading-row spread admits named overrides; the
fixed witness's disjoint inputs do not show that the existing language
proves arbitrary absence or disjointness. Conversely, the finite algebra
and model controls are not evidence of production language support or an
agent authoring advantage. The original pinned two-independent-generic
checker refusal remains a separate bounded observation. Neither fixed
Buildlib composition case requires that new mechanism; no broader
invented comparator or change to the original scope is justified.

**Decision:** separate fixed-shape comparator qualifies, but refine/hold
the broader feature utility hypothesis. No conclusion of generalized
compiler soundness, authoring improvement, workload or native performance,
actual CI, release/deployment, or qualification authority. The existing
dynamic Map[Any] manifest validation remains outside this narrowly typed
comparison and is not replaced.

## Reproducibility and receipts

The original #230 artifacts remain under the sibling
`lab203-record-composition/` path. Their input and public receipt archives
are independently anchored in this follow-up verification; two pinned
executables are hash-only (never uploaded), and original public
path-normalized receipts remain documented by the original normalization
map. All new follow-up artifacts, including all 27 raw receipt files in
`receipts.tar.gz`, are byte-exact with the completed private follow-up;
no new receipt normalization was needed.

`INPUTS.sha256` and `EVIDENCE.sha256` are retained verbatim. The former
references the original private packet using its historical sibling name;
`verify.py` resolves those referenced bytes from the original approved
public archives without extracting or executing either archive. It verifies
47/49 inputs by available exact contents or original normalization hash
bindings and two binary hash-only identities; all 27 new evidence hashes,
the observer-only substitutions, original hold, strict typed structural
parity and exact route bytes. Independent reviewer report, script, first
reader attempt and corrected reader output are also retained verbatim;
the reader-only count-regex correction is not an experimental rerun.
No XSH or model execution by this publication verifier.
