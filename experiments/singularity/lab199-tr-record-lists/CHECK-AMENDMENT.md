# Initial checker refusal and narrow host-source correction

First actual Stage2 candidate checker `xsht check --format json schemas.xsh`
returned rc2 before any candidate source execution. Both diagnostics are
`check.record-constructor`: new host `RecordShape` has two Int fields depth
and rows, requiring named constructor arguments. Original source and raw
stdout/stderr/exit retained in `evidence/first-check-refusal/`. Correct only
`RecordShape(0, 0)` to `RecordShape(depth:0, rows:0)` and
`RecordShape(depth, rows)` to `RecordShape(depth:, rows:)`. No semantic,
representation, parser or typed list scope change, no oracle revision.
Freeze corrected exact source prior to new checker invocation; wait for
root explicit serial window, retain original failure separately.
