# Ordinary sort-desc, canonical ErrorTest and intrinsic-message regression oracles

Evidence-only archival packet for existing native-program delivery research.
The [width-spread controls in #231](https://github.com/joshuarli/lab/pull/231)
cover a separate mechanism; those exact paths remain untouched. No new
research identifier, candidate translator patch, production test, generated
Rust, native build, native admission, native dispatch, or benchmark is
included or implied. No additional execution for this archive.

## Pinned actual ordinary references

All three original prospectively frozen experiments used the official Linux
x86_64 runtime XSH release4201fdd5ccafb958839a81aa25558a671ed31d9c.
Executable SHA256 xsh
67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d,
xsht
07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9.
All original input and original receipt manifests are preserved; original
controllers returned 0, no stderr; exact original sources remain unchanged.

### Sort-by desc-first ordinary fault order

The historical [XSH #1767](https://github.com/laputa-systems/xsh/pull/1767)
head95da7eec1aac431d32d2484e1384112da91b279c was the source review anchor,
not the actually executed runtime. The source-review hypothesis identifies
translation evaluation order in translate.rs Git2451a04f (lines1360–66)
versus ordinary serial_pipeline Git678f1723 (lines1101–16,1419–35).
No native output from that translation is observed here.

Three exact ordinary authored programs, each checker rc0 on both default
and forced-frame environments (6), followed by actual runtime (6). The
nonempty two-fault case sees desc's `10 / n` first, not key's `20 / n`;
empty collection must still evaluate desc. Each route agrees byte-for-byte
in stdout, stderr and status.

| Program | Expected and observed status | Complete observable result |
|---|---:|---|
| fault.xsh | 3 | stdout empty; division-by-zero; exact primary span 2:27–2:33 |
| empty-fault.xsh | 3 | stdout empty; division-by-zero; exact primary span 6:26–6:32 |
| values.xsh | 0 | stdout `[2,1]\n[]\n`, stderr empty |

The test controller compares full result equality across routes and verifies
the preregistered desc span, raw retained diagnostics include the exact
source line, caret and invoked executable identity. The two runtime fault
pairs are expected ordinary language behavior, not tests of hostile code.
Exact positive lists include the empty result. This supports an operand
order obligation for a future qualified native emission, not source
admission or a demonstrated native mismatch.

### Same-terminal canonical ErrorTest identity and retained-message order

Two ordinary authored modules each declare nominal family `SameName` and
variants `OutOfRange(message: Str)` and `Misaligned(message: Str)`, at
distinct module declarations. Classifiers match qualified family/variant,
and each module's own family only; the other falls to wildcard. Main
reports Result Ok/Err, classifier outcomes and exact error.message.
A saved Err is returned unchanged; a saved Ok proceeds to the subsequent
Beta error. Seven lines from each route, matching the prospectively
frozen complete text. Both checkers rc0 and both runs rc0 with empty
stderr, exact raw stdout SHA
ba687e77f2c920b18d292d08b0c681ab02af17c085f916bd05e0a62c4724ec94.

```
ok:1
alpha-range/alpha-range/other/alpha-range
beta-range/other/beta-range/beta-range
alpha-align/alpha-align/other/alpha-align
beta-align/other/beta-align/beta-align
alpha-range/alpha-range/other/alpha-range
beta-range/other/beta-range/beta-range
```

This is a **real ordinary multi-module** test of canonical family/variant
and message observations plus retained Result precedence. It does not prove
the native translator currently admits zero-child ErrorTest or any related
error-family operation. Single-source native snippet tests cannot substitute
for these actual separate module declarations. No source/authority
coercion or invented native refusal diagnostic. Future native qualification
must use exact owner-admitted real module package with actual native
dispatch of the relevant functions, preserve these ordinary outputs/faults,
and independently check normal/forced behavior and exact refusal limits.
No native result now.

### Intrinsic error.message with no declared payload

A separate original frozen one-file ordinary witness (#1773 source-review
scope, not executed natively) observes ordinary retained generic
Result[Int, Error] from parse_int: valid "73", invalid "bad", empty string,
plus a declared Bad(message: Str) and the matching named declared variant.
The runtime errors from the invalid parse branches have intrinsic message
behavior distinct from a declared record payload; these ordinary observations
alone do not establish internal representation identity or native admission.
Both actual checker invocations rc0; both ordinary runs rc0, five complete
lines byte-identical, stderr empty, SHA256
79fff0a7235542834be1cac9b71762282b5ec7db6125456bd887b3de50c07c37.

```
ok:73
invalid integer `bad`
expected integer
declared
declared
```

No ProcessError/RunError witness, external process, network or coercion.
A future separately qualified native intrinsic message operation must not
assume a declared error field layout for every Error. Preserve exact generic
Result and declared behavior; no native mismatch or product fix claimed.

## Archive scope

Exact authored sources, original preregistrations, expected outputs,
original controllers, source/receipt manifests and controller statuses
under sort/, error/ and intrinsic/. `receipts.json` embeds all twenty original command
receipt JSON lines (10 checker + 10 ordinary execution), including full
stdout/stderr bytes, status and original stream hashes. Raw stream files
are not duplicated. Only exact path-prefix aliases `${FIXTURE}` and
`${PIN}` substitute private fixture directory and pinned binary-directory
prefixes in receipt JSON and embedded stderr. No redaction of language
output, diagnostic span/caret, status or source; original/normalized raw JSON
and stderr hashes and per-alias replacement counts retained per row.
Original 63-entry receipt manifests remain verbatim (60 raw command/stream files plus 3 intrinsic controller files). Verified all original
raw hashes/stream identities and reversible exact alias substitution before
packaging. No credentials, machine paths, binaries, host/session details,
private authorization or extra native draft included.

Use `python3 verify.py` for metadata-only verification of stored evidence,
not for rerunning XSH. `REPRODUCE.md` explains optional replay with the exact
pinned pair in isolated future scratch subject to owner permission.
Decision: retain ordinary references; native admission and qualification
HOLD until separately demonstrated.
