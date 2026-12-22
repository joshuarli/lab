# Do the Buildlib edits work in context?

**Five of six** accepted historical excerpts passed in the full source
files they came from. The sixth broke an unseen caller. These are all
the submitted repairs and features archived in the [Buildlib](2026-12-22-buildlib.md),
[graph](2026-12-22-fleet.md) and [release](2026-12-22-release.md) screens.
They were selected on isolated success. This measures integration risk
on known answers. It cannot estimate the chance of solving a new task.

## Parent patches

Each link shows the model edit against its specific historical parent
in [Buildlib](https://github.com/laputa-systems/buildlib). The
[license](2026-12-22-proposals/LICENSE.buildlib) applies. Inspect
these as independent diffs. The two VM diffs use different revisions.
The historical fixes are already upstream. Nothing was applied to a
working checkout.

| Edit | Parent | Integration result | Lab cases in full file |
| --- | --- | --- | ---: |
| [qemu_log_text](2026-12-22-proposals/parents/qemu_log_text.patch) | `fbc913bf085341ba6e44e9bea40954eb4c111a52` | Preserved the ready marker despite incomplete UTF-8 | 9/9 |
| [changed](2026-12-22-proposals/parents/changed.patch) | `60de96440fca65ae2143d03bf776cfb1bd439373` | Passed a real local Git merge with a leading space in a filename | 9/9 |
| [new_capture](2026-12-22-proposals/parents/new_capture.patch) | `65f2489411aff4e5bb27cf977984e6c2cbd6d973` | Native reporter succeeded when TMPDIR was missing | 4/4 |
| [prepare](2026-12-22-proposals/parents/prepare.patch) | `a40db68bbf0a27880bfbe3aa33e75d25954def7a` | Matched the graph diagnostic test | 13/13 |
| [parse_required](2026-12-22-proposals/parents/parse_required.patch) | `c92aedf9ca574bcc4d25f2956d9f2fbd02b50e4f` | Passed all three workflow tests | 12/12 |
| [qmp_response, rejected](2026-12-22-proposals/parents/qmp_response.patch) | `4714b01706bcfcc04fb46591f0c7595559a09504` | Failed to check at vm.xsh line 178 | Did not run |

The five passing diffs still need review. For example the graph traversal
can revisit nodes and the capture helper added retries. A full file here
is one module and the tests selected for this exercise. It does not
cover all consumers, other changes in the original commit, installations
or production environments. None of these counts as a new fleet merge.

## What the excerpt missed

The [QMP task](2026-12-22-release.md) explicitly allowed changing the
rejection payload. The submission renamed `desc` to `message`, preserving
the protocol field as input. It passed eight cases and 69 additional
frames. Another function in the same file still destructured and
reconstructed the rejection using `desc`. That line lay outside the
supplied ranges. The full file produced `check.pattern-field` and
`check.error-constructor`. Its parent instead failed to compile the new
upstream test because the test expects `message`.

Changing the single forwarding line in a diagnostic copy restored the
[upstream mock QMP test](https://github.com/laputa-systems/buildlib/blob/9c47b7166647dcadcee01fc8d3615995b42c553f/src/buildlib/xsh/vm_test.xsh#L453)
and all eight original cases. The fix was manual. Keep the prior
standalone result and withhold integration credit. The author could
neither see nor edit the omitted caller. Future work that changes a
type needs an editable caller or a stable boundary specified up front.

## Reproduce

Use either [matched XSH pair](../../README.md#active-xsh-evaluation),
the offline Code Mode image, Python 3.15 and `BUILDLIB_VM` pointing to
a Buildlib checkout with the historical objects available. No FX,
model or new inference requests are involved.

```sh
.work/venv-task/bin/python -m pytest -q lab/test_xsh_operations.py -k buildlib_integration
```

1. Read the [fixed commit and parent ranges](../../xsh_history.py) from
   immutable Git objects. Apply each standalone and parent diff with
   `git apply --no-index` in a private temporary directory. Check the
   standalone digest. Re-extract the edited function sections with the
   original fixture adaptations. Require the same submitted text up to
   final newlines and every intervening or surrounding line unchanged.
2. Run each variant in a separate [offline module](../../xsh/integration_driver.xsh)
   with no network. Check the original filename first. Use the exact
   named test IDs and `xsht-config.ini` from each fixed revision. Require
   that the parent fails for the named reason and that the upstream fix
   passes. A missing ID, timeout or skipped test cannot satisfy the gate.
3. The upstream readiness smoke test passed even on the broken parent.
   The [additional check](../../xsh/capture_integration.xsh) translates
   the [Python regression](https://github.com/laputa-systems/buildlib/blob/3eb4747cc088353b83482ff70846900fa0226c54/tests/test_xsh_project.py#L95)
   to call the public readiness API. The missing directory broke the
   parent at `bytes-resize`. Its six imported dependencies are identical
   across the two revisions.
4. After the unmodified file passes these checks, append the existing
   lab caller in file scope, remove its module qualifier and exit before
   CLI dispatch. This permits testing private functions with their
   original visibility. Send the results back to the independent Python
   grader. Use the frozen cases, excluding the extended excerpt screens.

The six comparisons passed on each matched pair. The guidance run
also covered the seven historical before-and-after excerpts and 14
archived proposal checks. Discovery initially failed without Buildlib's
configuration and the leading `./` in the exact test IDs. The final
checks require the expected parent failure, including its diagnostic.
Keep the original queue timings and grades intact. This separate review
was performed later and adds no tasks to the throughput numerator.
