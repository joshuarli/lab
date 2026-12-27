# LAB-196 — private indexed-table materiality

[Research task](../../../docs/research/LAB-196-private-slot-table.md).
[Prospective local threshold and scope](../../lab196-fill-table/SCREEN.md).
[Exact source/product pins, independent oracle and actual results](../../lab196-fill-table/RESULTS.md).
[Independent rerun](../../lab196-fill-table/INDEPENDENT_REVIEW.md).
[Original file manifest](../../lab196-fill-table/FILES.sha256).

**Decision: negative bounded screen.** Actual unchanged XLD fill_table
on three complete public GNU compiler-archive mergeable entry groups:
1451/37/588 distinct entries and 49,152 table slots, exact in default
and forced frames. A/A root allocation 19,402,968 B /76,276 requests
and independent rerun 19,403,028 B /76,276, complete profiles with
identical exact output. The direct XXH3 child accounts for nearly all
of the function's inclusive requested traffic. Remaining nonhash
residual 447,538 B /194 requests (including required table output
storage) = 2.307% bytes and 0.254% requests of original observed
reduced root total. Independent reproduction confirmed the exact
same residual. Both below the 5% locally registered gate.

No optimizer, compiler source, roadmap or production change, no
whole-link or current native throughput claim. Do not extrapolate
the GNU archive input to the unavailable XLD musl fixture. Reopen
only for new exact full fixture attribution establishing materiality.

Reproduce and independently validate with existing archive digests,
source/runtime pins and original packet commands. The root-gate packet
is add-only; the original per-file manifest intentionally covers the
original files before the separate independent review receipt.
