# LAB-191 — supplemental source controls (preregistered)

Before executing the supplemental experiment, retain the original 187-row manifest, raw results, candidate patch and qualification receipt unchanged.

Exact baseline and treatment use the same donor and XSH binary hashes as PREREG.md and run.sh. Replay the four arms independently (original and bounded source analogue, default and forced frames), with identical inputs and exact stdout including full success hex; no unexpected stderr. No timings or performance claims.

Additional frozen controls:

1. Valid original donor STORED bytes plus a single trailing zero byte, claimed size 12: both return typed Malformed with original input name and exact message "<name>: malformed: a compressed section has trailing bytes".
2. Original donor STORED bytes, claimed size -1: both return typed Malformed with exact message "<name>: malformed: a compressed section is truncated". Repeat with the existing donor wrong-header bytes (seven zero bytes) at size -1 to prove size/header ordering; malformed negative size is classified before header inspection.
3. Exact-cap success. Python zlib compresses the deterministic 65,536-byte payload bytes(range(256)) repeated 256 times using Z_FIXED strategy, level 6. Independent Python zlib decompression must reproduce all original bytes. Both source arms admit exactly 65,536 and return bytes identical to this oracle; contrast the original experiment's distinct 65,537 declared-size refusal. The encoded track does not claim a particular maximum distance.

Generate the manifest and hashes before any XSH execution. Any mismatch is a disproof of this bounded comparison; stop, archive, do not adjust original results or promote production. A missing real-object corpus or real maximum-distance source witness remains a hold. CPU/wall and allocator behavior are deliberately not interpreted.

## Result (after preregistration)

The supplement was registered in the isolated content checkpoint caed0b39fa681ea86f025575b744ea1f2ab9396d before running. Candidate byte SHA256 remains 6260229db91eeb5d33f44912004f1108aaa9097a7ac47fdb4569162b6265c569.

All four rows passed in each of the four exact arms (16 exact observations). The checker admitted both supplemental scripts; stdout was identical across all arms, SHA256 71b591b0ef87b2d6722a592fa7e2d74ef44cde2dcf6432bdf26d25602ab2b7d2, no unexpected stderr. The independent Python zlib oracle's 65,536-byte content SHA256 is 7daca2095d0438260fa849183dfc67faa459fdf4936e1bc91eec6b281b27e4c2; the full hex output matched in every arm. The exact trailing and negative-size typed diagnostic wire matched the preregistered observations. See supplement-receipt.txt.

The original 187-row result is unchanged; these are four independent additional rows. The three exact real-object derived fixtures and actual source maximum-distance witness remain unqualified. No performance, runtime growing representation, allocator-failure ordering, poll/interruption, current bulk-link workload, product or release claim.

    sh run-supplement.sh /path/to/exact/xld /path/to/exact/xsh-binaries /path/to/new-output
