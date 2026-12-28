# Full-width signed ELF field-read reference (functional only)

The unchanged XLD six-kernel quality fixture at
`9b4b28a039462970f60b5f4f622af39662a62c0c` uses a synthetic
little-endian 64-bit field reader. Original `kernels.xsh` Git blob
`e743069c172cc58937c481c9d67d1c02647790a4` and `parity.rs` Git blob
`056218d46ae958f9422cc5848d036036881ffb87` are retained under
[frozen](frozen/). The historical throughput checksum masks each output
to low 16 bits and generates interior offsets, not negative/short/exact
final-valid offsets. It cannot establish preservation of the full signed
value or boundary behavior.

[The standalone XSH source](fullwidth.xsh) retains the owner
`pure u64(data: Bytes, at: Int) -> Int` helper verbatim, including
its checked guard and -1 sentinel. Unlike the historical throughput
checksum, it prints full signed values with case labels. The
[checked Rust comparator](fullwidth.rs) uses safe signed offset
conversion, checked endpoint addition, checked slice and exact signed
little-endian conversion. The two implementations have the same
observable sentinel on invalid offsets; a legitimate all-ones word
also returns -1, deliberately distinguished only by input/case label.
This is **not** a comparison to actual XLD's typed `LinkError`
field API or an oracle for the raw bytes.read_le error taxonomy.

## Frozen cases and independent value oracle

20 fixed controls: empty, seven-byte short, zero, all ones, high bit,
signed max, endian/reversed, negative, Int min/max offsets, len,
beyond/one-short, unaligned, exact final valid and adjacent invalid,
valid/invalid sentinel. Each seed (1, 19) also constructs 23 runtime-varying
bytes and probes all signed offsets -1..24 (26 rows). The
[preregistration](PREREG.md), [cases](CASES.json), [expected seed 1](EXPECTED-1.txt)
and [seed 19](EXPECTED-19.txt) preceded execution. Independent
mathematical oracle uses byte weights and signed modulo mapping,
not XSH or Rust implementation output. Reviewer independently
recomputed the oracle and inspected all nine child receipts.

## Actual evidence

Pinned official XSH ordinary release 34d13701b43f9850420efc98e68b0f87bec74565:
xsh SHA256 97807843b025a8194718a85f7beb5da2a6678261fa739e20995b1ab5bb6d4ad8,
xsht SHA256 2ef6ee8fd31b3134ad2c1e617271bf8cdc4830fca0226b665c8cca8d289e1fd9.
Two actual checker observations status 0; four ordinary runtime calls
(default/forced frames x two seeds) status 0, exact mathematical
outputs and empty stderr (184 labeled result rows).
One actual local Rust compilation status 0, followed by two functional
calls status 0, exact same 92 labeled outputs and empty stderr.
All 276 observed rows match independently expected results.

Rust toolchain nightly 2026-11-09 (1.102.0), x86_64-unknown-linux-gnu:
rustc SHA256 ca9d833d09469a534ca1449e71ca9961608409cdb257df96cf8035338fac28de,
driver ace7e2aa6ae11ca4c9b1edaf70701fc9390de38dd86bcf16bb8f22d5e658bd72,
LLVM 5b12901d3a06a2eca8eae8e0781f678a6b2213740e2754f90dc22aef3f23dc21.
Exact compile flags `-O -C overflow-checks=yes --edition=2021
--target x86_64-unknown-linux-gnu`. This is local functional evidence,
not equivalence to the owner's pinned musl compilation.

[Normalized command receipts](evidence/normalized-receipts.jsonl)
retain all nine original JSON digests and unchanged raw stdout/stderr;
see [normalization](NORMALIZATION.md). [Artifact metadata](ARTIFACTS.tsv)
retains emitted executable size and hash, not executable bytes. The
[read-only verifier](verify.py) recomputes all expected values and
checks command/route identity, exact raw hashes, status and observed
bytes without running a product, compiler or benchmark.

## Limits

No actual generated/native execution, native dispatch witness, timing,
allocation, assembly or whole-XLD claim. This does not extend the
existing six-kernel ratchet, nor establish a <=2x Rust target. The
functional reference can be reused as a correctness prerequisite for
a future separate native P0 experiment with genuine current artifacts,
exact musl/Forge target/tool/profile, independently retained operations
and characterized same-work timing. No such experiment was executed.
