# On-demand XSH API discovery

Exploratory follow-up to the [three lab ports](2026-12-22-operations.md).
Use the same XSH revision, signatures, generated guide, guests, Glimmer
build, low effort, limits and offline judges. First run the scripted
fixture. It requires a successful lookup of Path.rename and the expected
signature inside the guest. The model never sees the scripted conversation.
The default check instructions still reproduce all three original
baseline prompts byte for byte.

Use the following manual queue once in the same ticket order as queue 1.
No extra porting rows. Keep each result even if the author never queries
an API. Do not share diagnostics between tickets.

```sh
python3 lab/autonomy.py "$OUT" --tasks write_json publish run_gate --tools discover
```

Only the instruction for shell use changes. Ask the agent to look up
unfamiliar contracts and defaults with xsht api before writing. This
does not grant new capabilities. The guest already includes the same
verified xsht binary as the judge.

Under each result's calls, shells records the immediately preceding
shell requests matched by ID to tool replies in the conversation.
The first two command words distinguish xsht api, xsht check and other
commands. Compound commands are counted by their first words. Status
is the reported integer exit code or null when unavailable. A zero
status cannot establish that the answer was relevant or understood.
These are observations of the guest's reports. Only offline grading
determines acceptance. Do not store raw tool arguments or outputs in
the summary. No calls from a previous assistant turn are counted again
when the next message starts a new conversation turn.

## First screen

The [frozen instruction](https://github.com/joshuarli/qwen4/commit/1eab345c3ac1)
delivered two accepted finals in three tickets. The same-order
[check-only queue](2026-12-22-operations.md) delivered one. Wall time
including setup, loading, all tickets, grading and teardown was 307.42 s
versus 201.50 s. The Mac was shared. These small samples support a
mechanism check only.

| Ticket | Final | First observed correct | Calls | Output | Reasoning | Last prompt with discovery | Last prompt with check only |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| write_json | 6/6 | 62.14 s | 7 | 1,172 | 491 | 12,873 | 7,334 |
| publish | 6/6 | 79.55 s | 8 | 1,885 | 926 | 15,449 | 10,150 |
| run_gate | No delivery | None | 12 | 2,559 | 942 | 26,825 | 7,451 |

Both accepted programs passed on their first observed edit. All calls
reported usage, totalling 5,616 output and 2,359 reasoning tokens. Prompt
lengths come from each ticket's final completion in the dedicated oMLX
server log. These include the conversation and all tool responses.

The [publish proposal](2026-12-22-proposals/publish.patch) used
`fs.temp_sibling` and `rename(to: dest, overwrite: true)`. The two
earlier failures omitted overwrite. Five API shell observations included
three zero statuses, one unavailable and one 2. We cannot tell which
answers influenced the program. The new proposal has SHA-256
`e259565bf5ef49a5ad789439a181854a1d279a278bc9b7f1407804fa0ae0be28`.
After applying the inert patch in a private directory, the offline judge
reproduced 6/6 and passed 35 additional combinations of real, symlink,
file and missing sources with nested, Unicode and occupied destinations.
Run the following in the [same environment](../../README.md#manual-guest-queue).

```sh
python3 -m pytest -q lab/test_xsh_operations.py -k publish_proposal
```

The supervisor exhausted the request budget. The only observed edit
passed a Result to `process.wait_timeout` where it required a ProcessHandle.
No child started. A separate offline diagnostic captured the type error.
The last shell report had status 0 with an `xsht check` prefix. In a
fresh scripted guest, checking the same bytes directly returned 2 and
passing the diagnostic through `2>&1 | head -8` returned 0. The original
arguments were not retained, so this is one possible explanation only.

## Reverse order follow-up

For this repeat, record `check_solution` for exactly `xsht check solution.xsh`.
Other check prefixes keep the `check` tag. The fixture splits checking and
execution. Save prompt token counts from usage when available. No changes
to the model prompts, checks, grading or budgets. Repeat only the two
uncertain tickets once per instruction. Reverse both treatment order and
ticket order. Retain failures. Only consider broader use of discovery if
the publish result repeats without a regression on the process ticket.

```sh
python3 lab/autonomy.py "$OUT-discover" --tasks run_gate publish --tools discover
python3 lab/autonomy.py "$OUT-check" --tasks run_gate publish --tools check
```

## Repeat verdict

Keep discovery opt-in. Neither instruction produced an accepted final
in the [reverse pair](https://github.com/joshuarli/qwen4/commit/93ad54cbc4fe).
Both supervisor guests used all 12 requests. The checking instruction
alone did not prevent exploration. The matched guide itself encourages
API lookups. These are instruction comparisons with identical tools.
They cannot estimate the effect of having access to the API.

| Instruction | Ticket | Final | Edits | API observations | Last prompt | Calls | Output | Reasoning |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| discover | run_gate | No delivery | 2 | 5 | 20,499 | 12 | 2,179 | 684 |
| discover | publish | 3/6 | 1 | 3 | 16,499 | 6 | 1,292 | 615 |
| check | run_gate | No delivery | 1 | 7 | 27,174 | 12 | 2,639 | 1,066 |
| check | publish | No delivery | 6 | 0 | 9,948 | 12 | 2,851 | 1,442 |

None of the intermediate snapshots passed. Both queues have complete
usage and took 187.69 and 292.91 s respectively. The Mac had other
work, with 27% GPU use at the first preflight. Do not rank speed.
The last observed publish edit under the check instruction omitted
overwrite again. Its direct checker status was zero.

Discovery again produced the correct replacement operation. Its private
helper returned a Result and the outer `match try { publish(root, dest) }`
claimed success on all three filesystem errors. Adding only `?` after
that call in an offline copy passed all six. Keep the original 3/6.
The independent PUBLISH_TRY control reproduces this error on the frozen
pair with the same three failure indices. Run
`python3 -m pytest -q lab/test_xsh_operations.py -k 'operation_controls and publish'`.
This repeats the [JSON writer's error](2026-12-22-operations.md#mechanisms-and-replays)
on a second task and with an inferred helper result. Teach the difference
between handling an existing Result and wrapping it in a new one.
