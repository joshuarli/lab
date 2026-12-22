# Transfer to lab telemetry

Can the [module instruction](2026-12-22-fleet.md#module-results) help
on fresh ports where the agent must export a type and a procedure?
Keep the [manual guest](../../README.md#manual-guest-queue), original
generated guide, toolchain, model, effort and independent offline judge.
Use the same source and task description for both conditions. The
contracts explicitly say `export proc` and require the caller to use
the submitted type. Keep all trials and the held-out split sealed.

## Contracts

The lab checks the source hashes of the real Python functions and
their battery helper. All inputs are synthetic. Neither the guest nor
the submitted program needs live host access.

- **parse_host** consumes four strings from the power, battery, thermal
  and GPU probes. Match all five fields from gate.parse_host, including
  unknown values, a discharging battery on AC and multiple GPU records.
  Twelve cases. Ignoring a discharging flag breaks case 11, zero based.
- **memory_summary** reads a UTF-8 JSON Lines file. Match all seven
  fields from telemetry.memory_summary. Distinguish a missing observation
  from zero and a peak from the final reading. Keep the input bytes,
  regular file and directory contents intact. Twelve cases. Resetting
  the swap baseline breaks case 3. Treating KB as MB breaks case 7.

Each independent caller imports the solution from a different module.
Only the function, contract, helper, required constants, guide and
chosen instruction enter the prompt. The handwritten XSH controls and
all expected answers stay outside the author guest.

## Screen

In this order, run the offline controls, one guest per ticket with
the module reminder, then the same tickets without it. Both queues
start cold. Keep the second task warm in each. These are single paired
development observations. Report the first observed correct edit and
final parity separately. Incomplete queues provide no throughput evidence.

```sh
python3 -m pytest -q lab/test_xsh_operations.py -k 'operation_controls and (parse_host or memory_summary)'
python3 lab/autonomy.py "$OUT-module" --tasks parse_host memory_summary --aid module
python3 lab/autonomy.py "$OUT-control" --tasks parse_host memory_summary
```

## Results

Lab `437f123`, unchanged [route](2026-12-22-autonomy.md). Both
handwritten controls passed all 12 cases and the three mutations failed
at the named cases. No model run produced a correct observed edit. The
module reminder that helped two Buildlib ports did not suffice here.

| Instruction | Task | Outcome | Edits | Calls | Output | Reasoning | Agent s |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Module | parse_host | agent failed | 3 | 12 | 2,767 | 624 | 97.31 |
| Module | memory_summary | agent failed | 2 | 12 | 4,884 | 518 | 119.26 |
| Control | parse_host | submitted, failed parity | 6 | 12 | 4,552 | 1,022 | 110.33 |
| Control | memory_summary | agent failed | 4 | 12 | 4,577 | 1,163 | 118.97 |

Complete wall times were 243.21 s (4.10 setup, 16.07 load) and 256.87 s
(4.20 setup, 14.69 load), both **zero accepted tasks per machine-hour**.
Usage was present for all calls. Both start samples saw AC power at 94 W
and clear thermal status. The host was shared with compilation. These
numbers account for the attempts and do not establish any speed difference.

With the reminder, the host parser repeatedly used invalid raw patterns
for embedded quotes. Replacing the quotes with regex hex escapes exposed
missing documentation on both exported declarations, optional handling
and comparison errors. The memory port first used a block form of
`all_chars` that did not parse. The next edit used `not` as a prefix.
The checker suggests `!` on replay. The last call included a check result
with unknown exit status. The records do not establish whether the agent
saw the specific diagnostic in time. See the [accounting limits](2026-12-22-discovery.md).

## Manual diagnostics on the control

These are changes made **after** scoring. To replay, copy the named
solution, original caller and input into a fresh stage named for the
ticket. Change only the expressions below. Run the pinned offline
`codemode module "$STAGE"` and compare each JSON line with the original
`xsh_telemetry.prepare` expectations. Never execute a submission on the host.

The delivered host parser (`291e99e0812faa4a8d0edd6974ccb19dcbd20df18b6d3d8d0d53a326d4a934df`)
passed the checker and ran successfully. It treated `Str as Int` as a
character code and subtracted 48, reading 94 W as −434 W. Removing
the subtraction gave 11/12. Requiring the whole trimmed value to be
digits with an optional final W also rejected `20.5W` at case 8, giving
12/12. More general parsing remains unqualified.

The last observed memory edit (`815f0190d936377509d3586b59ed1f734a8af7102cddcc32b4dfa6816709e7fd`)
used `as Float` on an integer. Replacing that with `.float()` made it run.
Two separate problems remained. The required growth is the peak minus
the baseline. The page counter is followed by punctuation.

| Further change after conversion | Case 3 growth MiB | Case 3 pages | Passed |
| --- | ---: | ---: | ---: |
| Neither | −27.75 | null | 7/12 |
| Use peak swap | 104.25 | null | 7/12 |
| Parse digits before the period | −27.75 | 5 | 9/12 |
| Both | 104.25 | 5 | 12/12 |

Case totals alone hid the peak correction. Keep field-level diagnostics
outside the author guest. The small screen supports testing a compact
example of typed parsing and numerical conversion on fresh work.
Retain the Python references and the existing deployment.
