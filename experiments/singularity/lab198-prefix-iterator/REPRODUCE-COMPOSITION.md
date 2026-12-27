# Reproduce the current LAB194 × LAB198 composition

This is a separate semantic replay, not a combined allocation trial. Exact
LAB194 landed source `f840fb3a365832fa7fa7ee90a02b44f02199291b`;
the earlier final preview a16506a3 matched 21 source/harness/fixture/
archive Git blob IDs exactly at the landed source. Use the current
[LAB194 producer instructions](../lab194-wide-compiler/REPRODUCE.md)
and official verified 4201fdd5 Linux x86-64 Crabc tool pair to
materialize exact seven common source modules, actual historical case
chunks and family fixtures. Preserve both default and explicit bounds
and original holds. No LAB194 producer tests need reexecution.

From a fresh WORK/composition directory copy the exact landed LAB194
`lab/singularity/convergence/*.xsh` module and driver files listed in the
56-path manifest into both `baseline` and `candidate`. Copy frozen
LAB194 qualification scripts fuel_controls, type_controls, full_compare,
qualify_family, qualify_additional into both. Apply LAB198 numeric
candidate.patch to candidate only, path prefix stripped four components.
Copy LAB190 lex_compare.xsh and LAB198 prefix_compare.xsh into candidate.
Decompress the tracked LAB198 prefix-actual.json.gz and prior LAB190
independent-lex.json.gz if stored compressed; use the exact listed JSON
bytes. Copy prior LAB194 historical chunks into `historical`, its
`historical-cases.tsv` into composition, five exact family inputs and
LAB198 prefix-actual + original LAB190 lexical 60+13 into `frozen`.
Copy original accepted LAB194 raw archives into `archive` (three files
named receipts-historical/family/misc.tar.gz), and the unchanged
LAB198 isolated receipt archive into WORK/receipts-isolated.tar.gz.
The controller expects official tool pair in
WORK/../xsh-release4201fdd5-shared/{xsh,xsht}. Use fresh private paths only.

Copy `compose.py` into WORK/composition, verify the frozen
`composition-inputs.sha256` manifest and controller hash, then create
the private evidence directory and run `python3 compose.py`. Serial
1.5 GiB available + RLIMIT per child, 180 s per-process guard, no other
heavy run. Byte-exact comparison to accepted archived LAB194 output,
not regenerated or substitute oracles. The controller first checks
exact common/source inputs, then all 14 checker calls and six
prefix/Lexed observations, old 35 chunks with explicit4096 parity,
all 20 bounded donor/feature/residual arms, and four type/fuel controls.
Retain explicit 4096 cap failures, 16,384 qualification, no-schema and
range holds. No production changes, no arbitrary cancellation proof,
combined performance or RSS claim.
