# Frozen larger-host checks

`lab105/` is byte-identical to LAB105's corrected hand-authored fixtures
at the merged Lab receipt. The separate JSON records their candidate
expectations; original checker results/spans are LAB105's archived
`corrected-receipts/`. `candidate/` contains newly frozen hand-authored
inputs and independent golden stdout. They have **not been executed**.

Expected future-variant diagnostic canonical name may be qualified by
the top-level compiler identity; require the exact name NewlyAdded and
inspect qualification if the actual canonical spelling includes the
root. Exact original type/field diagnostics must persist. Alias-map
shadow control is specifically designed to fail closed, irrespective
of additional incumbent resolver diagnostics. If the existing checker
rejects any new fixture for unrelated syntax/module/effect reasons,
preserve failure and stop; repair only prospectively recorded source
syntax, without weakening expected behavior.

Run candidate direct value runtime only if the actual built checker
accepts it. Existing LAB105 runtime must remain byte-identical. New
direct-tail and explicit expression routes compare to existing nested
case, print subject before guard, evaluate the guard only on Shared,
and select special for code 1. Exact golden is independent handwritten
output; no runtime executed in this Lab. No invocation of author code,
consumer service or rejected fixtures. No new experimental toolchain
or actual model evaluation.
