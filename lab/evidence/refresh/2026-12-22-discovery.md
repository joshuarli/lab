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
