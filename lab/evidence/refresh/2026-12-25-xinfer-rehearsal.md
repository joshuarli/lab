# xinfer contained rehearsal · 2026-12-25

Follow [LAB-2](../../../docs/research/LAB-2-xinfer.md) and the
[xinfer queue](../../../xinfer/README.md). The fixture queue is drained
(5/5) and the native CPU boundary is recorded separately. This screen covers
the remaining XINF-0 gate: a fresh reader rehearsal and a contained
weak-worker rehearsal before XINF-1.

## What ran

- `make xinfer-check`: all five accepted fixture units replay exactly
  (`0/fixture/heads`, `layout`, `unpack`, `visible`, `layers`).
- `make xinfer-native-check`: the two boundary witnesses and the error cases
  pass again on the rebuilt pair at master (recorded output below).
- Fresh reader `xinfer contained reader rehearsal` (River warp child, detached
  worktree, no host tools beyond read-only repository inspection) recovered
  the milestone, next unit signatures, integration sequence, protected files,
  financial/anti-gaming controls and a list of ambiguous or missing
  instructions from the worktree alone. `ACCEPTANCE: met`. Its findings are
  carried into this document's "Documentation gaps" section.
- Contained scripted weak-worker rehearsal: [the harness](../../xinfer_rehearsal.py)
  starts the disposable diskless Buildlib guest with a filtered checkout that
  omits the judge, oracle, baseline and accepted fixture modules. The guest
  runs as uid 1001, has no network or host mount, and receives one argument
  file `xinfer/fixtures/visible.xsh` written from a base64 command. The
  coordinator judges the returned module outside with the frozen gate
  (`gate.evaluate` on public plus one fresh draw).
  - Correct candidate (`visible` accepted source): public passed, fresh passed.
  - Negative control (one extra `-1` in the window branch): public failed on
    4/9 rows, fresh failed on 8/18 rows, first index 3, reviewer-only seed
    preserved in `.work/tmp` only.

## Weak hosted author availability

- Muse Ember (`muse-ember-1.1`) through the Muse CLI returned HTTP 429
  `Subscription quota exhausted`; the window resets 2026-12-28T00:00Z.
- `gpt-6-luna` (`vault get CODEX_API_KEY`) is unavailable because the
  Secure Enclave vault is locked and this thread has no unlock authority.
- No paid route or local inference was used. The rehearsal therefore used a
  scripted weak author in the same contained guest and judge path; a live
  weak-author call can be rerun from [the harness](../../xinfer_rehearsal.py)
  when either quota window reopens:

```sh
python3 -B lab/xinfer_rehearsal.py worker .work/tmp/xinfer-rehearsal/worker \
  --kit .work/tmp/xinfer-rehearsal/kit \
  --xsh /Users/josh/repos/laputa-systems/xsh/target/aarch64-apple-darwin/release/xsh \
  --author ember --unit visible --judge
```

## What this proves, and what it does not

- The container route executes generated commands without host access, judge,
  oracle or baseline, and returns only the candidate module; the coordinator
  recomputes acceptance outside. The negative control fails with exact row
  counts. No fixture or guest output is counted as engine correctness.
- A live hosted weak author in containment has not been observed since the
  Muse quota window closed. Its re-run is an operational check, not a
  blocker for the documented loop: the same guest and judge path accepted
  the correct candidate and rejected the wrong one.

## Documentation gaps found by the fresh reader

1. The attempt bound is worded three ways (`stop after two`, `park after
   third`). Coordinator decision for the campaign: two attempts without a
   row reduction stop the unit for diagnosis; the third is not attempted by
   the same worker; park with the smallest reproducer after the third
   failed diagnosis.
2. No unparks rule. Coordinator decision: only a coordinator re-brief in a
   fresh worktree with the exact failing row and a changed approach; the
   original worker is retired.
3. The coordinator host role is the lab's existing trusted harness role and
   is not granted to any worker; tools-bearing authors stay in the guest.
4. Protected paths are those whose frozen hashes live in `xinfer/gate.py`
   (`cases.txt`, `glimmer.json`, public oracle digest) plus `gate.py`,
   `test_gate.py`, `baseline.json`, `native/*`; changing any of them needs a
   reviewed epoch and a fresh review.
5. `make xinfer-status` reports boundary cases as manual because the native
   gate is separate; the recorded output is in `xinfer/native/check.sh` and
   this evidence file.

## Native boundary independent review

A fresh read-only reviewer (`xinfer boundary review 2`, detached worktree at
master `5d33353`) checked the bridge against MLX-C 3a683463, the patched XSH
5490e600 tree and the native gate:

- Capability ids are monotonic; `tensor_index` maps `id - 1` with owner,
  thread and closed checks; stale aliases cannot alias a later tensor.
- `unsafe impl Send for Tensor` and `Drop` are sound: evaluators run and drop
  on one scoped worker thread; capabilities drop there through
  `release_owned_capabilities`.
- MLX-C wrappers are exception-safe; `mlx_array_new_data` copies the buffer,
  the stream is passed by value and its wrapper freed after the call, and
  readback requires `ready` plus finite aligned FP32 storage.
- The patch integrates `Tensor` through the registry, sema, resource rule,
  effects, program image (tag 54) and lowered ops; no omitted exhaustive site
  was demonstrated.
- The sandbox and negative controls in `check.sh` are effective; no Python
  linkage was found.

Verdict: APPROVE, no demonstrated defects. Verdict recorded as the required
independent review of the native tensor boundary before opening XINF-1.
