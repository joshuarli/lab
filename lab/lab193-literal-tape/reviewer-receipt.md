# LAB193 independent recovery review — negative materiality

2026-12-27 UTC; review only, no compiler/VM execution, source re-emission,
timing, Lean or optimizer work. Original draft head
`9a77aa4f0db01685ddc9a2dc679865b6e8d0e4c1` (#195), prereg
`d07e1b1a74da969e25cf796fcf7208d354fff2f2` at 06:53:40 UTC precedes
frozen controller `d2ceb38e0011c52c47585dc3c436b5d018494663` at 06:55:06.
Exact input source revision
`e01e061c547a8cd46f9dca9ea6d8f51b7c16b5c7`. Source and original raw
receipt fetched through GitHub, decoded and hashed locally. Original
`inventory.py` SHA256 `80ba23ad6a1b0f3f0e640b0ca3f26b16a9d98a6415baea651595c9da4aec015b`;
original `inventory.raw.json` 18,028 bytes SHA256
`47cf5f84ef7fdbc5d364bcad48c288ff8260ef52b3894c1c14e2aced24288a83`.

Nine immutable source/receipt hashes match their original registration:

| Exact input | SHA256 (decoded if encoded) |
|---|---|
| common pipeline | d13f6b3f0cefa01f7f9d2a7ca974764413d3e4858dbb056cbbb5b46a1c060a35 |
| common schemas | dffe3fb633caec3417c1ab7745bafd06085c61168876aa529f7143aaeee30b13 |
| WC10 source fixture | 6e4019e73d48e480895403ceb81547e981ce719f3d1c3e747064b1fe8330c48c |
| Count32 source fixture | 6e7aefe1af86fcaf0ef89ae0b12bae429b1dd24786fef5b5542d94c20e3331bc |
| LAB143 schema35 result.json | 853c9674cee60c70ec60b0834390cc797c796cac604bd1e196481e6f363ffcee |
| schema35 source fixture | 8a1d6f526ab9bc842b42f9f244f08e0895338da85ceee6938d5e0e36b821dd04 |
| historical actual-ir.jsonl | 345c08297893f5d04d9cca2c3aff98b1f86a29076b36d007d8f21807adbddec3 |
| historical corpus-sources.json | 2dcf6705002a74e6897c0910f07fcebd8bf9e0c214be20418ba45fa9bb3c7897 |
| historical owned reference.json | b72e05e2d6df3da1aebec431536634a393165fe09e8325151a0ee4daabba6556 |

Manual read-only audit of existing JSON receipts independently recounted
schema35 28 admitted (7 refused), 118 total functions/1,007 PCs, 54
entry-static reachable function occurrences/519 PCs; historical150 150
admitted, 397/6,609 total and 296/4,261 entry-static reachable. Source IDs
and reported source digests match; all 150 historical raw IR hashes match
their enclosing receipts. Each of the three schema35 and 28 historical
reported windows equals its recorded actual function/name/PC slice, all
two-instruction `int; neg` with matching negated scalar result; no recorded
fault window. The historical data cannot rescue a failed current gate.

**Missing inputs:** original owner A1/A2 WC10 and Count32 complete Program/Fuel
stdouts (expected SHA256 `792b691f51d2ae8f86dfd57e382ab6527b8a21ce37a6edec42b29165d218670c`
and `15c02d6fff0a4d95f23d506c50a002cb5b47526268d34e321071dc721bd70204`)
were not found in the accessible recovery cloud or a durable LAB186 archive.
The current LAB186 writer confirmed those previous local receipts are not
accessible. Their original reported zero eligible windows (0/2,430; 0/896)
are preserved as owner-reported, not independently reproduced. No baseline
rerun or fixture substitution.

The independent gate below is sufficient even with that qualification gap.
Its input is exact *already emitted* schema35 Program JSON. It computes
an upper bound by collecting the union of all consecutive 2–16 instruction
type-only closed scalar windows reachable by original direct-call closure.
It deliberately ignores branch-entry/refusal and operand-channel restrictions,
overlap, actual checked arithmetic and failure, so its union is a superset
of the original qualifying rows, not a replacement validator.

Run from an exact Lab checkout holding the amended experiment:

```sh
tmp=$(mktemp -d)
git show e01e061c547a8cd46f9dca9ea6d8f51b7c16b5c7:lab/evidence/refresh/assets/lab143-integrated-schema/result.json.gz.b64 | base64 -d | gzip -dc > "$tmp/result.json"
python3 lab/lab193-literal-tape/reviewer.py "$tmp/result.json" > "$tmp/reviewer.out"
sha256sum lab/lab193-literal-tape/reviewer.py "$tmp/reviewer.out"
cat "$tmp/reviewer.out"
```

Actual local invocation on separately decoded pinned bytes:
`python3 reviewer.py result.json > reviewer.out` exited 0.
Reviewer SHA256 `9b9f84babe12d8a0552ad47487fa39df127f61615f9534e73058175433cbc51a`;
raw output SHA256 `0155ccb533ba2445f66d6179b9369b0b209418b5c40bb0477d4908ce62795d07`.

```json
{"material_gate": false, "reachable_PCs": 519, "upper_bound": 9, "windows": [["bytes-field", "main", 18, 21], ["corrected-first-error-full", "main", 0, 2], ["corrected-first-error-full", "main", 6, 8], ["result-record-try-err", "main", 0, 2]]}
```

The permissive upper bound includes `bytes-field` PCs 18–20, but the
original PC17 `fallback-skip` has outgoing edges to PCs 18 and 19,
so this is correctly excluded by the original first/interior edge rules.
The union of all four permissive windows is 9/519 = 1.734%, below 5%.
The actual reported 6/519 bound is stricter. Because all three current
material gates are jointly required, the independent schema disproof is
sufficient to reject this narrow hypothesis. Archive the negative result
with the two unverified primary receipts explicitly identified. This is
static scope only, not new production, native, timing, compiler-correctness,
effect, cancellation or performance evidence.
