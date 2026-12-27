# LAB-194 independent bounded-arm source and replay review

**PASS, precisely scoped.** Exact candidate common source copied to an
isolated directory before the tests. Pipeline SHA256
`236854affc75999f7e5363e75c2ef7e4fa9f356e4661756ae5a5d7d8e90d498a`;
parser `edfc31815320218caf02d1b56154b6485006197dee45823de336ceda96fb0ad9`;
schemas `c62cb14bcc820eb9c0ab99b4b6e4d7c89a116d78f6506853ca4f02b11034f13a`.
Lexer unchanged SHA256
`921ade11e774b353dbc5f324604aa7d8204d09418e5b5b910d8bf2662b3a16c0`.
See candidate-final.sha256 for complete module closure. The four original
frozen donor JSON hashes still match LAB-194's prior manifest. Pinned
published XSH4201 x86_64 Crabc binaries hash-verified (xsh
67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht 07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9).
No producer source changes, publication, host/native or speed claims.

## Read-only source review

The explicit 1..16384 research API validates range before executing
existing prepared mode, passes the same logical remaining counter across
nested calls and preserves ordinary max_steps 4096 plus prior batch path.
No source-name scaling, special fixture recognized or different VM route.

Optional List uses typed lifts and presence bit, distinguishing present
empty from absent. General Result[optional] and optional record fields are
not admitted by the current leaf-only rules; do not widen them until
separate presence/ownership semantics exist. Direct standalone Str entry,
unnested general regex values, arbitrary two-argument range and unrelated
Int-tail-if remain outside this increment. The direct literal regex receiver
uses bounded actual pinned builtin rather than donor-specific recognition.
Raw multiline/block form explicitly held. The pipe is exactly one direct
first-argument placeholder; other forms explicitly unsupported rather than
rewritten speculatively. Str-tail-if is type-bound to preserve the existing
historical valid-source refusal and does not silently promote general
tail-expression support. Text operations and typed fallback remain bounded.
The byte-slice condition was parenthesized in final writer source, preserving
logical intended continuation-byte rejection. No security/verifier or
production-wide semantics inferred from this ordinary-language review.

## Independent actual test receipts

The review fixture and wrapper hashes were frozen before target execution
(three reviewer-*.sha256 manifests). First reviewer wrapper anonymous-record
shorthand parsed incorrectly, rc2 with diagnostics retained in check.err.
A new corrected wrapper changed only `consumed:` to `consumed: consumed`,
recorded in reviewer-corrected-wrapper.sha256 before running the correction.
No candidate or test acceptance oracle changed. The corrected three context
checker files are clean. Production reference executes all 17 selected
source cases both default and forced frames, 34/34 exact including
expected ordinary runtime failure and production-valid explicit model holds.
All candidate paired outputs are byte-identical across both host routes.

Four selected existing LAB-194 cases: all four selectable modes agree at
explicit 16384, exact consumed fuel (success with zero remaining), one
less than consumed (step-limit with zero remaining) and ordinary/explicit
4096. Values checked against the independent original Python integer
oracle and actual pinned production reference, not inferred from VM.

| Source case | Actual logical steps consumed (all modes) | Ordinary 4096 | Elevated typed/rendered value |
|---|---:|---|---|
| whole parse UINT64_MAX | 5720 | step-limit | true |
| whole decimal UINT64_MAX | 8350 | step-limit | true |
| whole false decimal UINT64_MAX | 8350 | step-limit | false |
| previously admitted max+1 add | 318 | success, 3778 remaining | WideSum overflow true, all eight limbs zero |

The exact-limit/one-less boundary checks verify consistent accounting,
not an independently proven universal source-to-IR step count. The
first three default failures remain visible and not described as
ordinary successful admission/execution. The final writer's full
38+35+13 and prior 1567 corpus gates are separate.

Eight additional benign source witnesses all exact relative to
production: left null comparison in both presence states,
optional fallback skips a zero-division when present and evaluates when
absent, raw escaped-dot regex positive and negative, zero-length slice
at an interior UTF8 continuation is a runtime error in production and
model's text-byte-slice, and slice at valid scalar boundary succeeds.
Two complete 16-element dense-eligible optional List witnesses (present
and absent fallback) exact. Concatenation of 512+512 bytes at 1024 is
accepted and exact. Concatenation of 513+512 succeeds on production but
hits explicit bounded model `text-limit`; triple raw regex is production
valid and explicitly refused at `regex-literal-scope` with no executable
functions. These two holds are separate scope limits, never claims of
production semantic failures or successful model execution.

8 guarded model processes, all pass, sampled RSS below 49,000 KiB.
No concurrent heavy writer execution and no timing comparisons. Replay
validation: `python3 validate_receipts.py` checks all expected renders,
scope holds, exact paired receipts and all 34 production oracle outputs.
`sha256sum -c FILES.sha256` covers normalized reference and exact model result
receipts and independent manifests, all verified. Model execution hashes:
fuel 50f357d7db0cf284f2ae35c5ff70a189c2bbddde50c918ef1bc1d8bb0a9848d6,
features 0b6649d7a343a1f3ff8c5fc6c25098df927a950384ba69437df921ce98a7a893,
bounds 51e3d07c02b89dfb75a2d22ab71640e6f8aa62c0883e54c39d2ee1abcfc2e208,
held 3cc5dbaebcfea99d043c16879b2d009aa2ba990a2819f740251e17b3721f5f1a.
Production paired reference raw SHA256 a87ed45a66bd63178ed3db59feb31916939897806ab113d380e03fb5ec4da931; normalized only the private scratch path prefix for the publication copy, whose SHA256 is 9571fe0509f94a7ef39493dc5911dd63e821e6b48632a4a1f2a96c4aff6302ba. The original raw local receipt remains unchanged.

Qualification only for this exact immutable candidate and these bounded
ordinary cases. Any common module change afterwards requires renewed
qualification. No wide production-XSH, default full-library success,
native, timing or abstract verifier proof claim.
