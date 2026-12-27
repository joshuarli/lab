# LAB-191 — registered valid maximum-distance source witness

This independent follow-up preserves the original comparison and supplemental receipts unchanged. Use the exact same four donor blobs, configuration, candidate and XSH 35e375a9 Linux x86-64 Crabc runtime. No new malformed compressed streams, targets, host actions, production changes or performance claims.

Hypothesis: for a valid zlib stream consisting of a nonfinal stored block of exactly 32,768 bytes and a final fixed-code block containing one length-3 match at distance exactly 32,768 followed by the end-of-block code, both the frozen original and preallocated bounded analogue return the stored bytes followed by their first three bytes. This is the DEFLATE maximum backward distance, not just a large valid result or an abstract maximum-distance model.

Freeze the deterministic literal bytes (given by the generator), whole compressed bytes, exact expected output and all hashes before XSH runs. An independent Python zlib decompression must yield the expected 32,771 bytes. Separately inspect the actual encoded bits with a narrow structural oracle independent of the writer, proving the stored-block length/complement, final block type and finality, exact length symbol, distance symbol and extra bits, end code, zero alignment and checksum. The oracle only recognizes this single valid structure, not arbitrary streams.

Compare complete output hex (no checksum-only acceptance) on original and treatment in both default and forced frames, exact kind and output, no stderr. Candidate hash remains unchanged. Bound each child to 90 seconds and 1 GiB virtual address space, use only isolated scratch ≤100 MB. Stop/archive if any mismatch, unsupported checker/runtime path or resource failure. Missing three preregistered real-object derived selections stay unqualified; no substituting this synthetic witness for them. No allocator/interruption/economic or real-link claim.

## Result

Registered before execution in isolated checkpoint 5c9b5b866a744d5a72cc75face95c322645d46d4. Both binary SHA256 checks and candidate/unchanged donor hashes passed. Checker admitted the two source harnesses under the 1 GiB virtual-address limit.

The separate structural oracle accepted the exact valid wire: stored 32768, fixed final length 3, distance symbol 29, extra 8191, exact backward distance 32768, output 32771. Independent Python zlib returned exactly the designated bytes. Compressed input 32784 bytes SHA256 766cb31587e683ef6b93cc06b919a3c0d026f544812d52f1974174461af44218; decoded output SHA256 01de41833210f640d0b898909f4a17bfa7b806c4f9fc3cbb4e6f8ad796027d32. Both source arms under both execution modes returned byte-identical full output (four observations), stdout SHA256 be55bfa850731450c4ed728e7e4c6caf13198f3b2a11942e57c04a214286d1f1, stderr empty. See max-distance-receipt.txt and the independent oracle.

Thus the prior actual-source maximum-distance hold is qualified for this exact synthetic valid stream, distinct from the model-only result. Three original real-object derived selections remain unrun. Previous receipts are unchanged; no performance, native/runtime representation, allocator-failure or current real-link economics claim.

    sh run-max-distance.sh /path/to/exact/xld /path/to/exact/xsh-binaries /path/to/new-output
