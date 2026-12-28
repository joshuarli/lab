Independent one-factor functional oracle only: XLD owner exact
9b4b28a039462970f60b5f4f622af39662a62c0c kernel e743069c and Rust
056218d4 unchanged, original ELF checksum masks low16 and excludes
negative/short/last-valid offsets. The exact owner XSH u64 helper is
retained; this standalone derivative prints full signed Int results
and tests runtime-varying 23-byte data at signed offsets -1..24 for
seed 1 and 19. 20 fixed controls include empty, short, high bit, max,
all ones (valid sentinel -1), unaligned, exact final valid, invalid
negative/len/beyond/Int extrema, separately distinguish sentinel origin
by case ID not wire value. Current pinned ordinary 34d13701 implementation
bytes.rs 0cd07a7f25e198608e0d7c835f6cad8417c360d7 lines809–832 uses
offset<0, width validation, saturating end, bounds, u64 conversion to i64;
so full high-bit value is signed Int representation, not unsigned.
Independent arithmetic sums actual bytes weighted little-endian then
signed mapping. Rust derivative safe checked signed conversion and
slice, no unchecked cast, no panic for the fixed valid-domain inputs.
This only qualifies the owner helper's -1 sentinel out-of-range
contract, not actual XLD LinkError field API or raw bytes.read_le Result
error taxonomy. No masked checksum alone. No native or perf claim.

One actual checker per route then two seeds ordinary/forced. Exact
stdout expected files and empty stderr, checker ordinary timing only.
Then small existing Rust nightly1.102 local GNU x86_64 functional
compile -O -C overflow-checks=yes --edition=2021; same seed inputs
and exact outputs. No target equivalence to owner musl build.
No amplified timing, no compiler/native changes, no download; stop
first mismatch preserve raw no tuning. Children max 5sec/1GiB ordinary,
10sec/1.5GiB compile, MemAvailable >=1.5GiB disk >=1GiB.
