# LAB-14 companion — real relocatable-link admission

Prospectively approved and registered by LAB-14 owner in [Lab #22, amendment C](https://github.com/joshuarli/lab/blob/34919ba17f674763f8ef2bb7c361ca7d79b5f2af/lab/evidence/refresh/2026-12-27-lab14-packed-records.md#prospective-amendment-c--bounded-actual-relocatable-link-admission). This companion is disjoint from the owner's layout evidence.

## Frozen inputs and run contract

- XLD `a18d27b6dd885f487a7a7d65623753e9f6183bae`, CLI root `src/main.xsh` SHA256 `22f328611e1f14d4a0733e723795b1f0810bfc3e50cbb80dafe2290a5327a73a`, source archive `8855121130d7e90d33e2e5202b2b39554164a0f1883d3d65c819c10478ad906d`.
- Actual published XSH4201 Crabc x86 binary SHA256 `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d` and matching xsht `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`.
- Exact already-existing GNU 64-member libxsh_net archive cohort (6,360,904 object bytes), original archive SHA256 `a0e0870039c61cde91053276a3debf48380d7e8c3c075984f07236cb812e85de`; ordered names `object.members` SHA256 `79fc961031423d3dab592df76f78d2be320399b3e25a778710883a1c81714dee`; per-member name/size/SHA manifest `b725b7d16471a46f05b3d9f5f4674ed133bba9b359448d3f0b77a93d4338e762`. Validate every member and order before use, no input substitutions.
- Current full pinned 1,217/1,309-object musl manifests unavailable (no supported OCI executor, only GNU Rust std, exact producer commit and prepared object closure absent locally; exact XSH producer push Test/Lint 51801921200/51801921284 returned no artifacts, exact XLD push/dispatch no runs). The GNU archive does not substitute for that fixture.

From exact XLD root invoke `$XSH src/main.xsh -- -m elf_x86_64 -r -o <fresh absolute OUT> <all 64 absolute object paths in original order>`. `XSH_MODULE_PATH=.`, `XSH_PREPARED_CACHE=off`, `LC_ALL=C`, fresh per-arm output/tmp/home/cache, no timing hook or native dispatch markers. Default and `XSH_INTERNAL_TEST_FORCE_FRAMES=1` one each numbered sequentially, max 90 s per arm. If successful and identical, instrumented `$XSHT runtime-stats --json REPORT src/main.xsh -- <same arguments>` once under same 90 s cap. Record status, complete stdout/stderr and SHA256/size of output for each. Fresh wait4 OS child rusage maximum RSS (KiB) and CPU/wall are context only; instrumented allocation requests, thread-local balance/peak are not retained physical memory or process RSS. Report actual observed values, not timing comparisons.

Green requires exit0, exact output bytes and stdout/stderr parity across arms and valid ELF64 little-endian ET_REL x86-64 output. Independently validate full output with GNU readelf 2.44 (header, sections, relocations, symbols/groups, lint) and checked-in independent XLD `dev/lab/verify.xsh` (has ET_REL branch; 90 s cap). On unsupported, failure or timeout save evidence and stop the whole selected trial; do not retry subsets or weaken semantics. No cold/warm speed threshold, no product claim or new core build in this admission. Candidate paired runtime experiment separately reviewed after actual persistent representation patch; only matched same exact GNU profile/allocator/features, one pre-existing-core baseline bin-only build and one candidate core rebuild. Real retained representation proof and ownership controls remain mandatory.

## Result — failed admission, exact refusal preserved

Actual all-64 default run on the verified current XSH4201 Crabc interpreter
exited **1**, no timeout or memory guard and **no output file**. No subset
retry, forced, stats or output verifier run was performed, following the
preregistered stop. This is a failed feasibility observation, not a runtime
workload benchmark or retained layout measurement.

| Receipt | Observed |
|---|---|
| elapsed context | 6,850,002,064 ns |
| user / system CPU | 4.994439 / 1.824448 s |
| wait4 max child RSS | 355,468 KiB (failure path, not retained data) |
| stdout | empty, SHA256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| stderr | SHA256 `abc9a2952110a0c05291f20127dea4385760db25612bb84a7ae1187dc7d5b51e` |
| raw controller receipt | SHA256 `871745209743d455553fdca042f1eb0596fc559f1894bd3edce49fff320b1ccb` |
| full actual argv JSON | SHA256 `40f23abd370246af995ef6138cb20e335547e5d00b159ac00ce3fe2374167251` |

The failure is on original member
`xsh_net-9187bc184f23c453.xsh_net.95d20376a2fee131-cgu.57.rcgu.o`
(SHA256 `ef1fed658a8faff6ed96e960927498ecb4d110fe3569a95db5ac059009456c05`).
Exact diagnostic apart from the absolute private object path prefix:

```text
xld: error: xsh_net-9187bc184f23c453.xsh_net.95d20376a2fee131-cgu.57.rcgu.o: malformed: a relocation in .rodata..Lswitch.table._RNvXs1g_NtCsjv3H08wFURA_4core3fmtRNtNtNtCscQJlGSsmxir_2h25proto5error9InitiatorNtB6_5Debug3fmtCscRuoFE69TZR_7xsh_net.95.rel lies outside section .rodata.cst4
```

### Independent read-only classification

GNU readelf 2.44 decoded the actual original object: section171
`.rodata.cst4` is PROGBITS, size4, entry_size4, SHF_ALLOC|SHF_MERGE;
symbol128 is a local SECTION symbol for section171, value0. Section182 is
a non-executable allocated data switch table, size12; its RELA section183
has three entries. First entry has offset0, `R_X86_64_PC32`, symbol128,
addend0. The other entries reference different data sections with addends4
and8. Header lint exited 0, with ordinary empty `.text` and
`.note.GNU-stack` warnings. This is a valid-looking data PC-relative
relocation, not an obviously invalid symbol or offset.

The pinned XLD [merge code](https://github.com/laputa-systems/xld/blob/a18d27b6dd885f487a7a7d65623753e9f6183bae/src/layout/merge.xsh#L44-L53)
returns a fixed AMD64 4-byte PC bias for kind2. Its
[rewrite](https://github.com/laputa-systems/xld/blob/a18d27b6dd885f487a7a7d65623753e9f6183bae/src/layout/merge.xsh#L449-L459)
computes `old.value + entry.addend + bias = 0+0+4`, then
[locate](https://github.com/laputa-systems/xld/blob/a18d27b6dd885f487a7a7d65623753e9f6183bae/src/layout/merge.xsh#L379-L387)
rejects values >= size. This explains the refusal exactly.
An x86-64 PC32 **data** relocation uses the actual ELF S+A-P place, not a
4-byte instruction-end adjustment. The apparent bug is that the merge
rewrite assumes instruction-end bias from the relocation kind alone;
non-executable data tables need a different treatment. This is a
separate owner-facing XLD correctness finding, not a confirmed fix, no
production changes or issue claim. A proper independently qualified
reproducer should distinguish executable instruction immediates from
non-executable PC-relative data fields and preserve existing merge
retargeting. No original-object or subset link retry was run in LAB-14.

**Decision:** decline this real relocatable link as an admitted benchmark.
Use the existing exact all-64 parse-only/census cohort and successful small
pinned real XLD link controls for any subsequent integrated packed
representation experiment. Primary full static-musl link and retained
memory decision thresholds remain unfulfilled. No conclusion follows
about the layout prototype's performance from this failure.

Owner-facing [XLD issue #1](https://github.com/laputa-systems/xld/issues/1)
is filed unclaimed with the original exact witness. A standalone assembly
source for an equivalent SECTION-symbol data PC32 relocation was assembled
with GNU as 2.44 and independently verified via readelf. Assembly SHA256
`26fe04c911faa35c1db1a188e4a6f482b21a637584bbe7227aba7b2b89a32331`,
object SHA256 `9e83828bb275bedd172b74b7baf7923d302fa270da9a5c7fc8f30c625c4a7827`.
The issue includes its complete six-line source, commands and acceptance
conditions. It was **not linked**: no extra XLD arm or selected object test
was run; original all-64 admission failure remains the only actual link result.
