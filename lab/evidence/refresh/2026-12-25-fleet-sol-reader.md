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

---

## Results

Nothing above this line changed after the first call. All 32 calls answered and cost $0.63 at list prices.

| Measure | Luna, in its run | Sol, sample 1 | Sol, sample 2 |
| --- | ---: | ---: | ---: |
| Known defects found, of 3 | 1 | 2 | 2 |
| Good patches reported on, of 13 | 2 | 7 | 7 |
| Of those, reports that change the mark | 0 | 0 | 0 |

**The hypothesis fails on the second half.** Sol found the quoted merge key in `stuff-cache-merge` and the wrong page test in `laputa-manual-index`
both times. In `stuff-claim-protocol` it both times named another gap and not the missing `--as NAME`, so that does not count.

Two independent reviewers checked each point on the good patches without knowing who made it. Both found **every point true and none worth a
change before merging**. Most need a rare state, such as a key handshake at the same moment as a scan. For all but one the
fix that shipped does the same. So "false" in the rule means here: true, but it should not hold up a merge. No mark of Luna's run changes.

### Decision

The rule's middle row applies: **Sol's reports go to the reviewer, not to the author.** Sent to Luna, they would put about half of the good patches
through another round for nothing, and one such round already cost Luna a good patch. For a reviewer they are a cheap list of
places to look, at 2 cents for each patch.

The prompt asks for defects that can be shown, not for defects that matter. A prompt that asks for the second might do better. That would need new
patches, because these are now known.

### Correction to the budget

The design says that the script starts no call that could pass the limit. The script as it ran did not guarantee that: it had no limit on one
answer and did not count a lost call. The run was never near it, with $0.63 of $5, no lost call and no answer above 2,200 tokens. The script now
limits each answer to 32,000 tokens, sets aside the most that a call can cost, and counts a lost call as that much.
