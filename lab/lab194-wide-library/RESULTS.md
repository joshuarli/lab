# LAB-194 — donor coverage census, 2026-12-27

**Decision: accept a next-library qualification target, not a compiler
extension.** The actual canonical compiler still refuses the full family;
no production or common source changed.

## Identity and reproducibility

- Lab compiler revision `3c6cdecb6aca12a5df4953a96a2e4d95ab67af91`;
  exact component Git blobs in SOURCES.tsv, all locally verified.
- Production pinned release `4201fdd5ccafb958839a81aa25558a671ed31d9c`
  Linux x86-64 Crabc. `xsh --version` confirmed source revision. Binary
  SHA256 `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`;
  checker SHA256 `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`.
  The three donor files in this packet are exact blobs from that revision and
  remained identical at observed XSH master `12ec751eb459b63b7dc98f3336f4f07507a530ba`.
- Independent census refreshed XTS main `452b1897415756a1f724d667a54be2cb1e176772`
  and XLD main `5250c84c711b32c3997798b110c3dd4d263e9f11`; no XTS/XLD
  product or owner work run or changed.
- Use the exact module closure in SOURCES.tsv; copy the small `probe.xsh`
  and case manifests alongside that closure, then invoke the pinned
  `xsht check probe.xsh` and `XSH_PREPARED_CACHE=off xsh probe.xsh -- CASES.json`
  with and without `XSH_INTERNAL_TEST_FORCE_FRAMES=1`.
  `probe.xsh` returns admission, reason, function count and baseline
  rendered result for each case; it asserts an empty function list on
  refusal. It does not run certified/banked/combined modes; future
  qualification explicitly must use the actual four-mode comparator.
- To regenerate reference cases, run the generators in order
  `make_cases.py`, `feature_probes.py`, `full_family_cases.py`,
  `extension_controls.py`, `alternatives.py` alongside the donor sources.
  `python3 collect_reference.py /absolute/path/to/pinned/xsh CASES.json`
  captures exact stdout/stderr, rc, input ID and route, independently
  compares to the frozen Python-derived expected result; no remote accesses.
  `python3 check_receipts.py` validates archived original results and
  route identity. FILES.sha256 lists all packet files except itself.

## Actual results

| Screen | Production reference (default + forced) | Canonical baseline |
|---|---:|---|
| 35 donor closure subsets / one full family entry | 70/70 exact | 18 admitted, exact; 17 empty-program refusals; route receipts identical |
| 13 independent feature witnesses | 26/26 exact | 3 exact, 10 refused; paired receipts identical |
| 34 whole-family entry wrappers | 68/68 exact | 0 admitted, 34 frontend:header, paired |
| 4 whole-family false observer controls | 8/8 exact false | 0 admitted, same early header refusal, paired |
| 2 alternative donor scopes | 4/4 exact | 2 default refusals; forced compiler not run |

Each admitted baseline returned the exact independent expected typed output
on both product execution routes. The first 18 are wide_less (4),
wide_add (4), wide_subtract (4), wide_bit_length (6). Six parse_wide_integer
cases and the single original full-family case refuse `frontend:header`;
five wide_to_decimal and five wide_draw cases refuse `frontend:statement`.
All refused outputs have zero functions and a nonempty refusal reason.
The reference includes UINT64_MAX + 1 overflow, unsigned carry and borrow,
leading zeros, invalid text, full-width rejection sampling, zero-bit
draw, byte-window exhaustion and offset. No claim of full huge-input or
whole applet coverage.

Feature witnesses: schema-backed Str parameters/returns, Str local and
integer *= loop pass. Optional[List[Int]] signature refuses header;
string concatenation refuses integer-type; byte_len, byte_slice with
named and positional length, parse_int with fallback, regex.matches,
pipe placeholder refuse statement; two-argument range refuses
condition:syntax; tail typed if-expression refuses nonterminal-expression.
These are observed independent small feature witnesses and source-grounded
frontiers, not exhaustive parser diagnosis. The donor uses the actual
single-argument range; we will not expand range unnecessarily.

The alternative scopes are explained in PREREG.md. Initial generator,
full-family and extension-control manifests were frozen before each
respective actual execution run; only after the initial scope census
was the expanded whole-family acceptance packet generated. This is not
a claim of remote prior registration.

No source edit, benchmark, new compiler, native compilation, hostile
artifact, generic type system or production improvement is claimed.
The follow-up remains a concrete useful target, explicitly gated on
LAB-186 and independent four-mode qualification.
