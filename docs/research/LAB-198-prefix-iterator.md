# LAB-198: Can the common prefix-test iterator be removed without changing byte semantics?
Status: completed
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
The isolated experiment and current-compiler composed semantic
replay now pass. The economic effect is limited to original post190
requested-byte traffic; native/consumer and combined allocation economics
remain unmeasured. No further factor is included.

## Decision
Adopt the registered numeric-only factor on the research compiler.
[Isolated result](../../experiments/singularity/lab198-prefix-iterator/RESULTS.md)
records WC10 −12.85916%, Count32 −14.95023% and Schema35 −14.92448%
whole allocation request bytes within the tracked peak gates.
[Composition result](../../experiments/singularity/lab198-prefix-iterator/COMPOSITION-RESULTS.md)
qualifies the exact current LAB194 compiler semantically, not economically.
No production/native/latency/RSS claim.
