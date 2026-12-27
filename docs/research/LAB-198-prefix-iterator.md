# LAB-198: Can the common prefix-test iterator be removed without changing byte semantics?
Status: accepted
Priority: P1 (assumed)
Effort: S

## Summary
After the qualified LAB186 token reuse and LAB190 quote-prefix factor,
profile attribution implicates a different shared helper, `numeric.prefix_at`.
Test a general loop representation change as one isolated single factor;
no changes to callers, the parser or production XSH.

## Motivation
Actual integrated LAB190 matched real WC10/Count32 and schema35 profile
receipts identify the nonnested prefix-call group as dominant. Exact raw
profile and runtime-stats data are already archived. It is materiality,
not proof the iterator causes the allocations or that loop conversion saves
them. Preserve original byte-oriented ordinary semantics and explicit
refusals.

## Design
[Prospective preregistration](../../experiments/singularity/lab198-prefix-iterator/PREREG.md)
owns exact source, receipt reuse, single candidate, independent oracle,
old regression and matched interruption gates. Require at least 10%
whole requested-byte reduction in both primary actual cohorts and no
greater than 5% tracked execution peak increase. Stop on failed gate;
no retuning or additional mechanism.

## Alternatives considered
A direct fixed-token discriminant/trie could remove repeated calls, but
would change lexer dispatch and obscure the narrower general range-loop
hypothesis. Leave that for a separately registered experiment only if
measured residual evidence warrants it. No new layout/ownership or
preparation work; keep prior rejected hypotheses closed.

## Open questions
Actual causal allocation mechanism, resulting economics and semantic
qualification of candidate remain unknown until this trial. Only the
common numeric helper may change, source owner and resource-slot coordination
with active LAB194/LAB197 required.

## Decision
Pending registered experiment. No production/native/latency claim.
