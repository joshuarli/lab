# Official TypeScript strict incumbent: separate ordinary-source supplement

**Qualified for the two exact historic ordinary sources only.** Official
TypeScript v7.1.2 static checker and emitted JavaScript execution match
the complete earlier independent graph and catalog wire oracles. New
environment, no source rewrite. The older LAB197 Node type-strip failure
remains recorded, and its preregistered historical conclusion is unchanged.

## Exact tool and input

The [official Microsoft Linux x64 compiler asset](https://github.com/microsoft/TypeScript/releases/download/v7.1.2/typescript-linux-x64.tgz)
was downloaded once, checksum-verified before safe regular-only
extraction: 11,185,715B SHA256
`aebf2043dea481bfe914e5c5243c3cd988ab3b390a412340de0f96583938e866`.
122 regular members/30,682,668 bytes; exact member manifest digest
`cf5209bd5b9b59a9569bde04ea49dab1446784364b1568353fc3fd0ef7316631`,
native compiler SHA256
`f76823e3c40a8aa7536129bb806afdc6d5c4ecde6d59cf5f275940ad5bc9176f`.
Package version 7.1.2, gitHead
`715a8bf8d11b6ffac48be74167ea8caefa09e7a7` matches XTS's pinned official
corpus comparator; the corpus archive is not this executable asset.
Node v24.24.0 executable SHA256
`564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd`.
Compiler binary/archive excluded from published evidence (member hashes
and exact public acquisition coordinates retained).

Unchanged complete LAB150 graph source (original ref 7da81180),
SHA256 `ffdf73eb2b505baab3d0e80b4b9f6a073e2a3dbeecc4982187a9782cb576fe43`
and LAB182 catalog source (original ref 089a9c23),
SHA256 `d9187e56792782be9a907c877a0cca05f51f2652ec0e3692f98aff24cc7ba416`.
All historic template, fixture and independent expected wire identities
preserved from LAB197 exact restored inputs. Compiler config per
isolated project: strict, noEmitOnError, ES2022, CommonJS,
moduleDetection force, standard ES2022+DOM libraries, explicit empty
types, skipLibCheck false, only compare.ts. Isolation avoids script
global name collisions; zero source changes and no added casts,
ambient declarations or weakened checked rules.

## Actual registered outcomes

Version command reports exactly `Version 7.1.2`. Five subprocesses
rc0 with exact receipts: version; graph strict checker/emit; graph
bounded actual emitted JS; catalog strict checker/emit; catalog emitted
JS. Both checker stdout/stderr empty. Both bounded Node `--jitless
--max-old-space-size=256` executions on exact compiler-emitted JS
produce byte-identical earlier wire and empty stderr.

| Exact suite | Source bytes | Emitted JS bytes | Output rows / bytes |
| --- | ---: | ---: | ---: |
| Graph | 81,043 | 96,653 | 276 / 28,705 |
| Catalog | 50,407 | 57,845 | 55 batches (273 requests) / 14,762 |

Graph emitted SHA256
`335ab37769629bbef7e10bb3d21a083cbed58638dd634c5ce97428fae431b885`,
actual wire
`fc1373d2af2101711e4e38f006a533ffc2433b569487d98c751d041605763609`.
Catalog emitted
`dfaee66406dd2acdad5a37d00b8f453e3cfd04b7d1c9c1d8513b25f92577aecf`,
actual wire
`77fd006dece81c1df7098b31f2a49fb3ba7bfc4713546936c880d83a1c47735a`.
Both full raw wires byte-identical to prior independent oracles. Exact
emitted ordinary JavaScript retained; not a handwritten translation.
No timing measurement or performance claim.

Independent reviewer validated all frozen compiler/member/source
identities, original preserved source bytes, project config, emitted
files and actual output, all 23 new raw receipt entries and all five rc0;
report SHA256
`19986cbf40ac61065e45e38d3a2414198173a71ca2a7eaf19b5c890c014d7971`.
Prospective frozen input digest
`a5513482b19fab9a15d06f17a8f7046a2db2a58fb4fe75c2baf272ed53b6f1c9`,
raw receipt manifest
`848eaa4950fc2cc8135323feab23107146a5d3f604c1546d2b343991d55952fb`.

## Retained hold and scope

Historical LAB150/LAB182 TS runtime evidence remains historical. LAB197
original and sole environment retry both failed before type stripping
for both suites: rc1, no stdout, same stderr
`ERR_WEBASSEMBLY_NOT_SUPPORTED` digest
`93d8e85ed343df75c2025fe9d63d5941a089280af2e8770ae96e74d6b8a5f2b8`.
All four original receipt triples and correction note included in
`prior-strip-hold/`. They were not rerun. The new official compile+JS
path is independently preregistered supplemental proof, not a rewrite
or retrospective pass of LAB197's prior conjunction or replacement
decision. Preserve strongest actual XSH and V6 baselines as measured.
TS graph string labels and catalog structural tagged Result do not
establish equivalent nominal family, effect or ownership guarantees.
No general language superiority, production or sealed/model claim.
LAB200 had no TS source and remains held, no synthetic comparator.

[Reproduction and integrity guidance](REPRODUCE.md).
