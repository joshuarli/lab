# LAB-52: Does isolating the slow ELF name fallback reduce real parser allocation churn?
Status: completed
Priority: P0
Effort: M

## Question
Leave the exact ordinary UTF-8 `names.decode` fast route intact; extract only its existing byte-by-byte invalid/escape-lookalike fallback into a private pure helper. Test whether the lighter hot function's actual interpreter execution requests less allocation traffic on the complete real XLD64 parser cohort. This is a source-level hypothesis about execution/frame shape, not a compiler or allocation-layout change.

## Motivation
Exact original prior all64 XLD A profiles show 25,648 name decodes and ~91.6 MB inclusive allocation traffic (~36.4% parser bytes), of which ~86.2 MB is local attributed rather than the two observed children. Read-only input extraction proves every one of those real names is ASCII/UTF-8 without marker lookalikes. The existing body contains a much larger cold escape algorithm that none of these actual names execute. A smaller common function may lower interpreter overhead without changing any decoding operation; attribution alone does not prove frame-size mechanism or savings.

## Design
[Preregistered exact fixture provenance, baseline gate, source split and independent slow/whole-result controls](../../lab/evidence/refresh/2026-12-27-lab52-xld-name-cold-fallback.md). Pristine original source only, not LAB42, not packed or ownership. Full actual 64 Objects equality, positive/negative name and marker collisions, prior 5,832 triples and 512 byte/framed gates, exact 225 normal/forced and tiny links, repeated ordinary execution allocation telemetry. Actual slow helper activation independently checkable. No further timing without separate quiet approval; no native, interrupt or full-link claim.

## Decision
**Reject/park.** [Actual outcome](../../lab/evidence/refresh/2026-12-27-lab52-xld-name-cold-fallback.md#outcome-reject-fallback-extraction-as-an-allocation-optimization): all64 complete Object and all malformed/PUA roundtrip controls, cold helper21 hits independently and0 in real ordinary corpus,225+225 gates and four tiny-link arms exact. Whole real allocation events/bytes effectively unchanged (−10.5 events/+844 bytes median), decode target only −7 events/−456 bytes. No demonstrated frame-saving benefit, no timing or native/interrupt/production claim.
