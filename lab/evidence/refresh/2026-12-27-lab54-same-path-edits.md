# LAB54 — fixed same-path valid source edits and restores (prospective, 2026-12-27)

## Question and no-overlap

LAB28 touched/identically replaced files and deliberately appended invalid UTF8, verifying original restoration. This study changes *valid UTF8* bytes in real consumed XLD source without changing path, inode, size, mtime or line count, validates an observable semantic output edit, and tests storing/reusing **valid** new images and exact old restoration. It is not cross-checkout, cross-selector, a cache-key proposal, semantic-equivalence proof or source performance benchmark. Prior LAB46 verified same-path complete scope across selectors. Here single argv fixed XLD version, no product/repo changes or deployment.

## Exact inputs

Published static x86_64 Crabc XSH4201fdd5ccafb958839a81aa25558a671ed31d9c xsh SHA67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d, archive SHA4892cbe21f18f017a692dd5dc88d8a3cc6984fafcaffb62dc43a35c324e7b6d9 and full release previously verified; confirm artifact and --version exact. XLD a18d27b6dd885f487a7a7d65623753e9f6183bae archive SHA8855121130d7e90d33e2e5202b2b39554164a0f1883d3d65c819c10478ad906d, 325-file exact path/hash/mode manifest SHAfa759b2284804b7736d9f0ce1a2a83bf24eeadae53f677e4324f5722b9944734. Fresh private root-stripped extraction from original archive; verify every path/hash/mode, no symlink, no other source changed before, between restored states and after. One fixed cwd/leaf inode, backup exact originals outside source. In-place fixed-length byte overwrite with explicit preimage verification; restore mtime from independent backup and verify original device/inode/mode/size/mtime after each edit; no attempt to preserve ctime. Do not attach to a host or modify actual repository/actual user tool. Both edits are scratch-only source controls, never committed as product changes.

Source exact predeclared edits (zero-based offsets, verified separately before run):
- Comment-only valid UTF8: src/cli/table.xsh line65 plain ordinary comment "# The names that the donor, or this table, ignores." at offset1778 bytes names→flags (5 bytes, same source line and size 10427B/168 lines). Original SHA9666b429639339e0be0e9708418fe4dff4d2d3daa8a752204920a49ea732049b, changed SHAffcd9ee9e454ba5a769c9c7ca10eaea57a7372de0b52e748f83fc90ac50ac572. Imported by src/cli/arguments.xsh line8, table used in parse, actual comment has no semantic request effect; do not infer general equivalence from output. Restore exact original before next variant.
- Semantic leaf valid UTF8: src/cli/identity.xsh line4 export const VERSION contains "mold 3.1.0" at byte175; replace last 0 at offset184 with 1 (1 byte; 14184B/252 lines unchanged), original SHAe7e36e1090f873db55d22d573d4decd39c8dd4ac2c637d4dd7b004c59d02d557, changed SHAcf8a21d01923572ce171505780c2e44242e5adc1cac1dd04477e6bab5b05a837. Imported by src/cli/arguments.xsh line7, parse line625 selects identity.VERSION for --version; src/main.xsh ShowVersion prints the announce lines. Output expected changes exactly digit 0→1, not a semantic guess. Restore exact original.

All argv fixed src/main.xsh -- --version, rc0 stderr empty. Original and comment expected 78B stdout literal mold 3.1.0 (8293c8b8f50c0fddb35cfb02ec1af445732841c0; compatible with GNU ld)\n, SHA3b24deddb4718cc50530c17a5361f5bba1209b8145dac87675aa98798a74368b (actual LAB28 baseline). Semantic expected same 78B literal mold 3.1.1 (...)\n, SHA0dc8c04da62eb073047bd3d1e942c7a6b0803f20e616667a9a2e87c2b01386ac. Exact stderr/status/output compared against independent per-variant cache off and literal. No linker invocation/output files; version-only real CLI.

## Exact source proof and expected disposition

XSH4201 src/runner.rs blob2065c5e35c37a5f45747710ef0e671206e12b4d5 :673–684 Complete scope since no marker, --version not help (cli.rs:347). src/prepared_cache.rs baf019a6b3fd4b966e2810acaa1db83f0bbce81d :440–513 replays manifest paths, validates canonical/inode and rereads actual source bytes; :555–563 creates manifest/closure entry, :588–603 appends closure source digests and hashes manifest+source digests, :747–753 publishes image and manifest. Thus source content change should fail existing closure image identity even for ordinary comment, and restore exact old image can hit if both old image and valid manifest retained (manifest stable when layout unchanged here). Neither mtimes nor same output proves semantic equivalence. Expect initial miss/store, each changed variant first miss/store and new whole-image key, repeated hit, exact original restore hit current content key, with no stale output. If actual miss on restore or otherwise unexpected cache state, preserve receipt/shape and stop claiming existing reuse; no workaround. Exact return on hit runner:716–718 and prepared_from_cache :868–912 before ordinary check; receipt counters logical no measured body count. Proof handling promoted/trusted/full as actual policy, no changes.

## Fixed protocol

Coordinate no timing contention. One scratch source checkout, one fresh private absolute 0700 cache and separate unique absolute receipt paths outside cache; cache-off means XSH_PREPARED_CACHE=off. Same empty private HOME/TMPDIR, XSH_MODULE_PATH=., strip inherited XSH_* controls, no external services. 90s per process/600s campaign; continuous MemAvailable >=1572864KiB, stop on timeout/guard/output mismatch/source identity mismatch. Exactly 11 calls in order:
1. original off; 2. original cached (miss/store); 3. original repeat (hit).
4. write comment only, off; 5. comment cached (miss/store distinct whole-image); 6. comment repeated (hit same variant); 7. restore original, cached (hit original image expected). Validate exact source manifest restored.
8. write semantic leaf only, off; 9. semantic cached (miss/store third whole-image); 10. semantic repeated (hit same); 11. restore original cached (hit original image expected). Validate exact source manifest final.
After each capture receipt v1, status, stdout/stderr, guard and cache snapshots names/hash/byte sizes, no binary uploads. Before/after each leaf mutation record exact SHA, size, mode, inode/dev, mtime/ctime and line count; compare original stat mtime/mode/inode/size, ctime only observed. Use trap to restore original scratch if interrupted; verify no user/source changes. Preserved source and cache image sets: after original cold one manifest and whole; changed valid variants each adds exact distinct whole image and may add proof/fingerprint on first hit; same original manifest expected if source layout unchanged, old image hashes immutable, no image rewrite or eviction (fits budget); restoration no new image and exact old hash. Compare expected proof policy and module/unit/entry-count receipts where applicable (complete scope ordinary, no dynamic modules). All cached variant and repeated outputs must equal admitted off exact counterpart. No timing or cache fingerprint relaxation. No code patch or optimization until measured evidence; a successful result means actual existing content identity and restoration already correct for these controls, not a claim of low granularity recheck or all possible valid edits.


## Result — valid edits invalidate, repeat and restore reuse existing whole images

Preregistered ead7952925f2e5b785417585afc834931d152f93. Exact binary/archive/manifest and entry/source SHA verified; version xsh 0.0.1 (4201fdd5ccafb958839a81aa25558a671ed31d9c). All 11 fixed controls executed once in order, no timing, no guard abort (22 sampled start/end entries min 4,766,836KiB vs threshold1,572,864). In-place source edits verified exact intended preimage, resulting variant SHA, fixed line counts. Source table identifier dev65040 inode749560 mode644 10427B/168 lines, identity leaf dev65040 inode749558 mode644 14184B/252 lines; exact nanosecond mtime both 2026-12-26 12:45:43.000000000 -0800 unchanged before/after each edit. ctime advanced normally and is recorded, not forced. All 325 source manifest paths/modes/hashes verified on original, comment variant, restored original, semantic variant, restored original and final; only expected valid variant bytes differed, exact source restored.

| Actual control | XLD version output SHA prefix | Entry lookup / store / proof |
|---|---|---|
| original off | 3b24dedd | disabled / none / none |
| original cold | 3b24dedd | miss / stored / none |
| original repeat | 3b24dedd | hit / none / promoted |
| comment off | 3b24dedd | disabled / none / none |
| comment cold | 3b24dedd | miss / stored / none |
| comment repeat | 3b24dedd | hit / none / promoted |
| comment restored | 3b24dedd | hit / none / trusted |
| semantic off | 0dc8c04d | disabled / none / none |
| semantic cold | 0dc8c04d | miss / stored / none |
| semantic repeat | 0dc8c04d | hit / none / promoted |
| semantic restored | 3b24dedd | hit / none / trusted |

Every process rc0/stderr empty/78B exact expected stdout, cached bytes and status identical to independent off variant, semantic version output changed exactly one digit and both restores returned original. All receipt version1 single entry/no preparations array or canceled, module/unit counters zero. Per-case stdout SHA original and comment/restored 3b24deddb4718cc50530c17a5361f5bba1209b8145dac87675aa98798a74368b; semantic changed0dc8c04da62eb073047bd3d1e942c7a6b0803f20e616667a9a2e87c2b01386ac. No stale version output.

One manifest identity/bytes remained (62440b1b9bbeb4494d94f954fae8a62354e92aae5355270b9a3c8f3587d75bb1.manifest.xshprep 80,350B SHA d1c41a7ea0f47e52f55056018d1274f623da08763414570582f1aea0f751cf75). Three actual distinct whole images, all 10,345,181B, immutable across subsequent steps:

| Variant | Whole key | SHA256 |
|---|---|---|
| original | c25f5ac978a3fcacec43d13ef121a8ac01ee0634c7f3f3c28833b7b42c0f962c | 1b04df3fd33793b1dbdf5e46f8ead87959352f0b9d7a8c40d5b6bbb6d44d3f0c |
| valid comment | 2447e90b63d0505a8aac4a3ce555e18bffc722d4adf925424c71afb61faf6566 | 385d66e5aa0456fcf65f7cd925a5f82a1e9d4428cad6e19e19a50001fe9149f7 |
| valid semantic | 0a35dc709982f2d8c5e7fd93cf5b97afb2cc9ea070dd3153cd6ebc8019c15183 | 07bb03b009ffa2b0784cd06db5fd5e4e4dbe96f5b9c67f539a9fce10633367eb |

Each first hit published its ordinary proof (782,269B each) and initial executable fingerprint marker; no unexpected image or manifest, existing whole images unchanged. Restoration exact content hits trusted original product without a new image store or source checker path per source, not measured function count. Changed comment **does** incur whole image miss despite unchanged visible output; safe current content identity behavior. No semantic equivalence shortcut inferred from one version output or similar image size, no cache-key/proof relaxation, no timing or incremental recheck-granularity claim. Semantic changed edit also miss then reuse, correct.

Decision: existing valid content invalidation and exact restored-image reuse confirmed in this fixed real entry. Negative opportunity for a bug fix or restoration-cache enhancement in this case. Further incremental reuse beyond whole image after valid changed source would need independent verified source-semantic contracts and measuring actual ordinary check work; not authorized/proven here. Original LAB34 phase release remains held.

[Raw receipt archive](../../lab54-same-path-edits/raw-receipts.json) blob7c0fa2017c440c4db557ab89b5dfacc9ceddf47c (remote fetched byte-identical), 72 exact UTF8 files, 24,716 raw bytes, including original71 raw receipts and receipt manifest SHA efdd65f2d1ce824ce057ff41c1d041bd9596e2547727069ef3020e871b0928a1. Per-file size/hash/text, reconstruct exact original bytes and verify. Includes edit device/inode/mtime/ctime/path/hash/line rows, exact stdout/stderr/status, guard, cache snapshots, source verification. No binaries or source repo publication.
