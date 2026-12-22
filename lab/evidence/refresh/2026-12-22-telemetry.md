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
