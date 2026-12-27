# Independent XLD private indexed-table allocation materiality screen

**Decision: defer, bounded negative.** No new optimizer or source changes.

## Exact inputs and actual source

Current XLD main observed `211459cc5918047e1abcc2bb67dc9f6406e46765`
at the source check; `src/layout/merge.xsh` Git blob
`85327b59f0d0133a35e4d0d7ae4a1abe1089ef49` (same at earlier
5250c84c); exact `fill_table` body SHA256
`6c1b32db9aac55d0df7fd721bb636cef9931b0c31a3eef8a245530afad5a3ef5`.
Unmodified dependencies `src/debug/xxh3.xsh` blob
`83baa95974eaee80b2e5d3ebf89c3cf115bef4b3` and words.xsh blob
`dfec401e420cd86e717d747c50ba460434980bb7`; exact xsht-config.ini blob
`7c942deb08a4385fea4861dabb78acb69b861005`.

Official XLD runtime lock `68e80f1e6d63f8fc3ea953cc795dd89a654397e9`,
x86_64 Linux musl release, exact downloaded and independently checked
size/hash and `--version` both products: xsh SHA256
`89b180a7533cf8d29b1aa2c6ee3af11c5da0a2597f825e6bd2fa37e6ce5eb003`;
xsht SHA256 `e2fc55956cc4dfe8a99db9f4d49503e62c9b3f21cb5048a499e9844c993f478c`.
No new toolchain build.

The independently parsed complete installed public compiler archives
libc.a, libgcc.a and libstdc++.a are GNU x86-64 objects, **not** the
unavailable matched XLD runtime-fixture musl object closure. With the
actual SHF_MERGE eligibility, first-seen group/dedup and string
termination rules, select the largest complete distinct group per
archive. Counts 1451/37/588; no 4096 entry cap reached; each table
uses 16384 slots. All group sizes and exact archive hashes recorded
in cohort-manifest.json. Full dependent fixture inputs must not be
substituted with these.

Frozen before actual target run: SCREEN.md; extractor SHA256
`4a4829a081d783ff2e9abffd06272d96b06a2f860a589087da8aa0980dc8e0e2`;
cohort manifest `f7e668d3ac27f1c4e7ae7ceba3670d67b28a6a6615bfe7a8e49d4f2f0c5bd0f5`;
independently modeled cases and full expected table JSON
`6eac3b4ae1ae9a565c278755cdb1b3602954e765e7746730a6011ed95ac0c0d8`;
owned actual input JSON
`c30225b9f3a3ca89e232f622c365f1f52fc061a0a1407fe2fd003dca7296e258`.
No copyrighted binary object data is included here; regenerate from
exact public archive hashes. `extract_groups.py` uses independent
Python ar/ELF reader and system libxxhash's XXH3_64bits for full table
oracle; record that library's identity on replay. `screen.xsh` retains
exact original fill_table function, not a source rewrite: only module
imports and owned observer outside its body.

## Actual receipt

First checker attempt did not resolve root module paths; exact original
xsht-config.ini above then admitted unchanged source. An unavailable
/usr/bin/time command failed before starting a target; guarded Python
runner replaced it, with 60s timeout/1GiB sampled process RSS stop.
Actual five target runs were status 0 and empty stderr (ordinary default,
forced frames, A/A runtime-stats, profile), same table output SHA256
`a6dddd1db20f0a0fd5a2f099e681b59ace51ac3d3fd854b9a11447c755964387`.
All 49,152 full slots including empty ones exactly match the independent
oracle across three tables, not an abbreviated checksum. All five
sampled RSS peaks below 35 MB. No performance/timing claim.

Unprofiled identical A/A execution requested allocation count 76,276,
bytes 19,402,968, tracked execution peak 1,720,316 B, live balance
89,902 B. No RSS/live attribution implied by requested traffic.
Complete profile contains 214 sites / 563 edges, no dropped/omitted
paths. Root fill_table (three calls) includes 56,979 requests /
14,063,146 B; the direct of (XXH3) child (2,076 calls) accounts for
56,785 requests / 13,615,608 B; the only other direct child word_and
(2,076 calls) has zero allocation. Profiled nonhash residual
194 requests / 447,538 B. Compare to unprofiled A/A root execution
traffic only as a labeled scope/materiality screen, not exact
allocator attribution: approximately 0.254% requests / 2.307% bytes.
Even all residual includes allocation of the required output list:
three 16384-entry dense signed-int tables have theoretical numeric
payload 393,216 B if 8B/datum; difference 54,322 B, no physical
payload measurement and no inference of a proven uniqueness mechanism.

Both screen fractions below independently preset 5% gate. No evidence
of repeated full table copies per insert: almost all inclusive
allocation belongs to hashing rather than the private slot mutation.
Neither compiler mutation nor alternative map representation justified
by this reduced screen. Prior actual XLD map-rewrite variant regressed
whole allocation bytes by 1.4% at historical pin; do not reopen it.

Current landed columnar x86 fixture history at 68e80f pin shows
7.424 GB execution bytes / 34.30 M requests and resolved owner followups
#1731 list-field sharing and #1734 type cache. Actual full current
fill_table exclusive share remains **unknown**; older phase ceilings
cannot stand in for a new profile. Do not extrapolate this GNU input
to XLD musl, whole link, native or product speed. XXH3 dominates
this reduced kernel but earlier owner already optimized words helpers;
no fresh actual mechanism or independent production task qualified.
Reopen only if a new exact full XLD fixture profile isolates a
material nonhash slot-write share rather than existing completed
or owner-active paths. This negative screen does not prove all
private mutable tables behave alike.

## Replay

Verify the official runtime binaries, exact source module blobs and
archive SHA256 values first; use the original modules from the pinned
repository in src/debug, exact config, and unchanged screen.xsh.
Regenerate cases.json with `python3 extract_groups.py`; input JSON
is the same case objects with data strings decoded to lists of byte
integers and expected removed. Compare JSON output table with each
expected in order, as in original run. Use `run_guarded.py default TAG
bin/xsh screen.xsh -- input.json` and forced mode separately; then
`run_guarded.py default TAG bin/xsht runtime-stats --json TAG.json
screen.xsh -- input.json` twice and `bin/xsht profile --quiet --json
profile.json screen.xsh -- input.json` under guard. Profile copy
normalizes only the isolated absolute working directory prefix; no
measurements changed. A.A receipts retain actual times, not analyzed.

Independent hash library identity: system libxxhash.so.0.8.3,
`XXH_versionNumber() = 803`, SHA256
`7dd49b353facbee50c371d0559ce29db5afee5ac33249ca5c7068420fb642762`.
Raw locally retained profile SHA256
`0a5768336df29c3ff3037cf3bf6e30c55981ddfd4ea73db888683d3f4ecbde5a`;
path-normalized deliverable
`d6cf345a1cb047bf4e020035143ccf52245926bcf21ecdb74897181caf2dd187`.
