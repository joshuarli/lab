# Emitted Rust staging screen: bounded control evidence

**PASS scoped controls; HOLD all six public generated corpora.** No
production lint, borrow-checker equivalence, soundness/completeness,
actual native build, or performance result. This separate evidence
records both an original substantive failure and its separately
prospective corrected derivative.

Original screen stopped at its first real public excerpt (rc1,
`Runtime impl not unique`) after 13 isolated lexical controls passed.
The exact inherent Runtime item and a parameter-position impl Trait
inside a Program method were conflated. No original Rust compiler
controls or corpus scan ran. The original candidate and raw receipt
manifest (68447079 / 5eff93cc) remain immutable. The paper derivative
049bffa3, frozen candidate 3a62be34, failed static review before any
execution: duplicate unrecognized receiver names and higher-ranked
where-bound `for` could be missed. Separate prospective amendment
be8322cb, exact candidate 2168f52e, fixes only these two conditions;
two extra header fixtures were added before execution. No tuning or
retry after this one amended controller run.

## Actual result

Original preregistered 13 isolated scanner controls + six excerpt
controls + 18 header controls (16 prospective, two amendment) = 37
exact passes. Actual after-#1751 generated staged bytes_from_ints and
concat excerpts and before immutable-only excerpt are clear-local.
The explicitly synthetic inverse-staged excerpts (NOT the missing
owner failed file) have four from_ints pairs (poll, enter_call,
xsh_76_byte_shift, leave_call) and one concat pair (poll). Unbalanced
excerpt holds. Original owner #1751 E0502 is documented only as an
owner-reported failed XLD generated Rust build; its failed file is
not versioned in this evidence and was not reproduced.

| Public generated corpus | Recognized Runtime signatures | Known translated helpers | Candidate count | Hold |
|---|---:|---:|---:|---|
| before |52|77|0|word_sar unsupported-nested-scope, line 547|
| after |52|80|0|same, 549|
| master |53|86|0|same, 558|
| #1754 |55|87|0|same, 558|
| #1755 |54|87|0|same, 560|
| #1756 |54|87|0|same, 560|

All corpora remain HOLD, not absence of hazard. Source identities and
actual offsets are exact in the archive. Branch hypotheses are not
actual failures. Scanner ignores arbitrary ownership, aliases,
lifetimes, unsupported lexical syntax; single-colon exclusion may
miss arbitrary field initializer; arbitrary one-argument closure
semantics not supported. It is not an exhaustive unsupported-syntax
detector or a borrow checker. Mutable outer/two-phase and shadowed
receiver cases deliberately held. No production adoption.

Pinned direct rustc `1.102.0-nightly (5b7b37aef 2026-11-08)` actual
version, loader/compiler/sysroot identity as recorded. Thirteen isolated
Rust metadata-only controls: eight accepted and five refused as
expected. shared-mutable-block E0502, shared-translated-call E0502,
mutable-outer-conflict E0499, nested-control E0502, multiple-hazards
two E0502. No linking, target runtime, native-program build or XLD.
Scanner AS128MiB/10s; compiler per invocation AS1.5GiB/30s, one
serial process, recorded environment. Final controller rc0 and 56
raw manifest entries (805f887a); independent reviewer checked 43 JSON
rows (19+18+6), 15 process receipts/stderr/stdout/hash/caps, eight
metadata hashes and five exact rejection codes. Original rc1 and
first derivative static hold independently retained.

## Reproduction and privacy

Archive includes common frozen inputs/25 complete public source files,
three exact candidate/controller versions, both executed raw histories,
the prospective amendment/diffs and independent review readback. No
compiler binary or emitted Rust metadata binary included. The eight
metadata hashes and byte sizes are retained as separately audited
observations, not reconstituted files. Original raw manifests retained:
every changed private path-bearing receipt/traceback is normalized
only by exact prefix substitution, with original/normalized sizes,
SHA256s and substitution counts in NORMALIZATION.json. Tokens
<ORIGINAL_WORKDIR>, <AMENDED_WORKDIR>, <PINNED_RUSTUP> identify owned
private path prefixes, not real paths. Original local receipts are
immutable. Embedded original stdout/stderr digests refer to original
bytes; portable verification maps normalized files back to those
recorded hashes without claiming reconstruction of private prefixes.
Shared inputs are archived once in common; the original and derivative
manifest paths are relative to their respective originally complete
workdirs. No private absolute path or credentials included. The
metadata-only verifier checks frozen archive/readback, not rerunning
the scanner/compiler or substituting new proof.
