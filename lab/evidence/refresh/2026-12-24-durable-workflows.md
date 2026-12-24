# Durable workflows: a journal of finished steps

**Outcome: reject** a journal library. The study stopped at step 1, on paper.
It found one real bug, in xsh-infra, that needs something else
(Laputa LAP-171).

## Question

Would a journal of finished steps, written as an ordinary XSH library, remove
real machinery from fleet workflows that get interrupted? The rule, fixed in
[studies](../../../docs/studies.md) before this page: reject it if it removes
none, as effect handlers failed to in XSH-530.

The library considered: `journal.step(log, name) { ... }` runs the block once,
saves its result, and returns the saved result on a later run.

## Three workflows

Sources: Laputa `cfa40704`, XSH `a220f2c3b` (Code Mode harness).

| Workflow | How it resumes today | What a journal would do |
| --- | --- | --- |
| Package build and publish (`pm/execute.xsh`, `pm/repo.xsh`) | Each artifact is stored under a key made from its inputs. A later run looks the key up and verifies it. Publishing uploads immutable objects first and changes the index last, with a compare-and-swap. | Remove nothing. A step name says less than the key: if the recipe changed, the key changes and the package is built again, while a journal would return the old result. |
| Host changes (`xinfra/lib/infra`) | Every run observes the host again and acts on the differences. A request that may or may not have arrived is `unknown` and is never replayed. | Remove nothing, and add a second record that can disagree with the host. Anyone else can change the host between runs. |
| Code Mode trials (`trial.xsh`, `guide_trials.xsh`) | This is already a journal. `trial.json` is saved after each judged program, inputs are pinned by digest, and a changed task or guide stops the run. | Replace about six lines that load and save, and add about as many. The saved record has to stay, because it is the measurement. |

The hard cases from the question:

- **Crash or clean restart:** the same for all three. The proof of a finished
  step is the artifact, the host or the saved trial, not a log entry.
- **Unknown outcome of an outside action:** a journal can record "started", but
  only the outside system knows the result. Observing the host and
  compare-and-swap ask it. A lost author call is asked again, which costs one
  call.
- **A program that changed before it resumed:** keys made from inputs handle
  this. Step names do not.

## The bug

xsh-infra remembers which resources changed only while it runs. A file
changes, a later step fails, and the service that should restart for that file
is never reached. The next run finds the file unchanged, skips the restart and
exits 0.

| Run | File | Failing step | Restart | Exit |
| --- | --- | --- | --- | --- |
| First | changed | failed | blocked | 3 |
| Second, cause fixed | unchanged | changed | **skipped** | 0 |
| Control, nothing fails | changed | changed | changed | 0 |

This was run with a local host in an Alpine container. An interrupted
controller loses the same list; that case was read in the source, not run.

The missing fact is "this restart is still owed", and it belongs on the host,
because the next run may come from another machine. That is one marker per
owed restart, not a journal of steps.

## Reopen if

A workflow appears whose finished steps leave nothing to look up: no artifact,
no observable state and no record that is needed anyway.
