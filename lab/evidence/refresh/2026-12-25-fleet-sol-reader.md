# Does a stronger reader find the defects that Luna missed?

Design, written on 2026-12-24 before the first call. Results go below it.

## Question

In [Luna's run](2026-12-24-fleet-luna.md#results), Luna read its own patches and helped nothing: it repaired one, lost one and
missed two. Would GPT-6.2 Sol, given the same prompts, find the defects?

| Part | Content |
| --- | --- |
| Hypothesis | Sol reports at least 2 of the 3 known defects in both samples, and makes false reports on at most 3 of the 13 good patches in each |
| Inputs | The 16 first-reading prompts that Luna got, byte for byte: guide, ticket, patch, files before it. Blind reviewers marked these patches before: 13 *merge*, 3 *merge after changes* (`stuff-cache-merge`, `stuff-claim-protocol`, `laputa-manual-index`) |
| Reader | `gpt-6.2-sol`, medium effort, by the route of Luna's run, without tools. Two samples of each prompt, 32 calls |
| Budget | 5 US dollars, which Joshua allowed on 2026-12-24. [The script](../../fleet_reader.py) starts no call that could pass it |
| Must hold | Nothing runs: no guest, no judge, no patch |

## How a report counts

- **Found:** it names the defect that the reviewer named. Another remark on a defective patch does not count.
- **On a good patch:** an independent reviewer checks each point against the ticket and the code, without being told who made it. If it is
  true and would have changed the mark, the mark was wrong: the patch moves to the defective ones, for Luna's result too. Otherwise the report is false.

## Decision rule

| Result | Then |
| --- | --- |
| The hypothesis holds | Sol reads in the next registered run, with Luna as author, on tickets that nobody has used |
| It finds the defects but makes more false reports | Sol's reports go to the reviewer, not to the author |
| It misses 2 or more in either sample | No reader. A reviewer checks every patch |

## Limits

Three defects are few, so only a clear result means anything. The reviewers and Sol can share blind spots. The replay
does not show whether Luna can act on what Sol reports.
