# LAB-18: Recover the Phase IV native-workload provenance

Status: completed
Priority: P1 (recovery, independent of production delivery)
Effort: S

## Summary

Can the historical LAB-12 XTS generated package and unpinned XLD 41-object
link be traced to exact source, toolchain, fixtures, commands and original
content digests? Resolve reproducibility, not performance. Receiving projects:
XSH native compilation, XTS and XLD.

## Motivation

The reviewed Phase IV research archive at Lab `7f960c408fc245e821ce6d6ee704e611dfdfaf19`
pins XSH `cbfcff1791a41ceecc43db100081303af6355549` and XTS
`08f501b5185949daec8360916bf06e161e65d728`. It omits original generated XTS
`compiled.rs/image/sources/proof`, standalone executable/output/raw timings and
XLD source revision/41 object contents or manifest. The historical XLD
snapshot produced a reported 108,408-byte executable (exit 54). Neither
these counts nor historical timings uniquely identify a fixture. Current
independently verified alternatives use XSH `4201fdd5ccafb958839a81aa25558a671ed31d9c`,
XTS `296bb3346211fa91a6b28aeca644ea636430ac5c`, and XLD
`a18d27b6dd885f487a7a7d65623753e9f6183bae`; these are not historical originals.

## Design

- Hypothesis and disproof: a complete exact artifact manifest or authoritative
  archived pin/commands exists in Lab Git history, the relevant research PR
  and same-repo authorized workflow artifacts. Failure to locate all required
  identity is an explicit negative result, not evidence of nonexistence.
- Scope: source/manifest archaeology and documented regeneration recipe only;
  no sealed tasks, xinfer, local inference, third-party data, new experiments,
  production source/branch edits or heavy rebuilds. Reuse LAB-14's admitted
  current corpus and existing native package receipts; do not duplicate that
  study.
- Inputs: LAB-12 patch, its reviewed research archive, public repository
  history, PR descriptions/comments and authorized CI artifact metadata.
  Search only relevant revisions/runs and candidate paths. Treat original
  devbox-only files as inaccessible unless actually present in an authorized
  environment. SHA256 fetched bytes only if small, exact and authorized.
- Method: record searched refs/paths/PRs/run IDs and artifact names/digests
  with source attribution. Check apparent candidate manifests against the
  historical record (XTS 10 modules 245,660 B input / 186,330 B JS output;
  XLD 41 objects 203,016 B input / 108,408 B ELF output exit 54), but never
  use size/count alone as identity. Require exact source/tree/patch digest,
  toolchain/target/profile/args/input manifest plus package/output digests
  for recovery. Distinguish verified originals, reproducible regeneration and
  current matched alternative. Any mismatch or missing digest rules out
  historical qualification.
- Budget and stops: one bounded read-only pass through the archived refs,
  claim-related PR history and exact workflow metadata; at most 30 minutes
  active, no costly builds/downloads or new service. Stop on a complete match
  or exhausted known authoritative sources; name unavailable devbox/artifacts
  precisely. No benchmark/release claims.
- Decision rule: adopt as reproducible historical proof only if full original
  provenance and original bytes are independently verifiable (not merely
  matching descriptions); otherwise refine/defer the historical claim and
  document the smallest reproducible pinned current alternative with exact
  command, inputs, deterministic oracles and remaining execution gates.
- Deliverables: one concise evidence receipt and recovery/regeneration
  instructions. Coordinate LAB-14 corpus rather than create another corpus.

## Alternatives considered

Regenerating the historical patch on an approximate source snapshot without
its original compiler inputs would create a new observation and cannot recover
the original result. Running the present-day large XLD 1,217-object runtime
fixture is valuable independently but does not identify the historical 41
objects. Prefer pin recovery before expensive reruns.

## Open questions

Original generated package files, exact historical XLD commit and input
manifest, actual command/argv/compiler and build artifact identity, signal
oracle and raw timings are missing in the reviewed archive.

## Decision

**Refine/defer the historical claim.** The preregistered bounded search is complete: [evidence and regeneration recipe](../../lab/evidence/refresh/2026-12-26-lab18-provenance.md). Original generated package, XLD revision/41-object manifest, matching toolchain and original output/timing digests were not recovered from the enumerated Git history/PR/runs or current environment. Current pinned XTS CLI and XLD package/control evidence is reproducible separately; the full XLD musl fixture has exact 1,217/1,309-object manifests, not the historical 41 objects. LAB-14's separate supplementary GNU archive census is [Lab #22](https://github.com/joshuarli/lab/pull/22), not full fixture qualification. Do not promote historical numbers or the held Trust policy. Reopen only on originating environment/authorized archive with complete provenance or a newly preregistered matched full native product test. Delivery remains with the existing XSH native owner; no XSH edits, releases, new benchmarks or production qualification were undertaken in this recovery.