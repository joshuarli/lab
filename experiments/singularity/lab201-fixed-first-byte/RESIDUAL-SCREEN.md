# Post-LAB198 residual first-byte partition — positive materiality screen only

Read-only assessment of actual isolated LAB198 treatment profiles and source, separate from combined LAB194 qualification. No candidate, source change, new lexer, native/production change, host access or execution. The prior LAB190 quote predicate and LAB198 numeric.prefix_at single-factor loop already landed/qualified separately; this is a different factor: avoiding calls known impossible from a first-byte check, not changing the shared prefix implementation.

## Source and precedence

Exact post190/198 unchanged candidate lexer SHA256 ffd0c0cdeddbd9e81f3592b7921c8632ad13edee5868e9268074f8eff7bfa413, Git blob d8977807843a241dea3d59c648b7d7226f1030e0; actual post198 numeric helper SHA256 03727217178faf0526527efb6ae017fa27571dc55241a96a1f8ef1058a65c26c. Private fixed_at at actual source line34 walks immutable supplied specs in original order and always calls numeric.prefix_at(source,at,item.text) per visited item. Three and only three actual caller sites: raw_forms before ordinary literal/identifier handling, error_redirects before identifier handling, punctuation after identifier/numeric handling. No prefilter in those paths. Current lexer tables:

| ordered list | spellings | max first-byte bucket |
|---|---:|---:|
| raw_forms | 3 | 2 (r) |
| error_redirects | 2 | 2 (E) |
| punctuation | 32 | 3 (=, >) |

All are distinct nonempty ASCII spellings; every strict-prefix short spelling follows its longer variant (e.g. E>> before E>, -> before -, == and => before =, >= and >> before >, ?? before ?, etc.). `scout.py` checks this rather than assuming sorting; stable filtering by the first-byte value preserves all possible matching order regardless. Raw/literal/quote fallback and error/identifier/numeric/punctuation phase priority must remain unchanged. Literal/token spans and full text payload unchanged. Existing source `numeric.peek(source,at)` delegates to byte_at optional with -1 for no byte; prefix_at first comparison uses exactly that lookup at at+0. Comparing the same byte first cannot discard a genuine nonempty prefix; preserve empty suffix match in any general helper, even if current three lists are nonempty, and preserve remaining candidates' checked at+i arithmetic. Match bytes, not Unicode scalar conversion, no new decoding; handle EOF, truncated suffix, interior byte offsets and invalid/negative/sentinel cases by existing semantics, not normalization. The lex_flat callers already have local source byte b. No current caller accepts an externally arbitrary spec list.

Plausible single-factor intervention: cache the source leading byte once and, using the same original ordered supplied list, reject only a known mismatch before invoking the unchanged full prefix helper. A generated stable partition may be preferable only if computed from the same original declarations (no manually duplicated spelling-to-tag table, no fixture-specific logic, no second lexer). Include all per-item filtering, new guard, bucket/partition build/load/copy costs. Retain existing tags/order. Earliest successful prefix still wins; no longest-match heuristic that changes ordering. Any actual implementation requires one common writer after current integration. Source-level mismatch removal may reduce call/poll/observer checkpoints; preserve proof obligations, run independent direct and full Lexed including prefixes/truncation/UTF8/EOF, full previous 1,567/4,476/11 holds and current 194/198 explicit budgets, independent oracle/typed controls, exact Program/Fuel and bounded interruption evidence, no broad cancellation theorem. No parser/numeric edit or competing LAB199 closure work is justified by this screen.

## Actual profile ceiling and guaranteed count opportunity

Six isolated post198 complete separate treatment profiles (B1/B2, two per WC10/Count32/schema35), execution status0, no dropped/omitted calls. Direct prefix_at site file lexer.xsh bytes2743..2783 has exactly 3 fixed_at parent edges; sum edge call counts equals site calls. All prefix sites nonrecursive; do NOT add parent fixed_at/lex_flat/compile or child shared peek inclusive attribution to this region. Plain whole runtime tracker separate. Exact same counts/attribution per repeated treatment profile (small whole plain Count noise only). Profile byte attribution ceiling is **the whole region**, not savings forecast, and incorporates profiling allocation overhead.

| cohort | fixed-prefix calls | prefix site inclusive requested bytes | plain whole requested bytes B1/B2 | entire-site ceiling | minimum impossible calls |
|---|---:|---:|---:|---:|---:|
| WC10 | 44,390 | 182,713,928 | 413,615,929 / 413,615,929 | 44.1748% | 22,880 (51.5431%) |
| Count32 | 42,912 | 176,190,264 | 301,053,818 / 301,054,682 | 58.5245% / 58.5243% | 24,832 (57.8673%) |
| schema35 | 64,949 | 265,613,256 | 459,021,923 / 459,021,923 | 57.8650% | 35,202 (54.1994%) |

For each exact parent edge, current child calls are compared with parent call count times the maximum corresponding first-byte bucket length (worst input distribution); guaranteed count of impossible-prefix calls is the excess, not per-call expense. This does not assume particular input characters or uniform per-call allocation.

| cohort | raw form parent / child / max | error redirect parent / child / max | punctuation parent / child / max |
|---|---|---|---|
| WC10 | 4090 / 12270 / 8180 | 4070 / 8140 / 8140 | 1730 / 23980 / 5190 |
| Count32 | 3200 / 9600 / 6400 | 3200 / 6400 / 6400 | 1760 / 26912 / 5280 |
| schema35 | 5313 / 15939 / 10626 | 5167 / 10334 / 10334 | 2929 / 38676 / 8787 |

Current error_redirects max bucket same as its whole list, so no minimum exclusion assigned to it; may have more valid first-byte misses, but not claimed. Total max after filter 21,510 / 18,080 / 29,747 calls. Actual allocation traffic per excluded input unknown; filter still loops, and added guards may themselves allocate. No subtracting some estimated percent of inclusive bytes or CPU. No new timing claim. The independently identified count opportunity and large possible attribution region justify considering a prospectively registered single-factor candidate only, not positive economics or publication.

Repro: `scout.py /path/to/exact/isolated/198/work` reads current candidate lexer, six existing B profile JSON and corresponding separate stats receipts, verifies complete attribution and parent edge identities, writes scout.json with profile digests, ordered table census and absolute counts.
