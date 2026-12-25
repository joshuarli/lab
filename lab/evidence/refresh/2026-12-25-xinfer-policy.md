# xinfer policy modules by a paid author, 2026-12-25

Prepares XINF-4 and XINF-5 of [LAB-2](../../../docs/research/LAB-2-xinfer.md)
while XINF-3 is in progress elsewhere. Joshua allowed credits for this work on
2026-12-25. The amount is the 5 dollars of the earlier runs.

## Design

| Part | Content |
| --- | --- |
| Question | Can GPT-6.2 Sol write xinfer's admission and block cache policy in pure XSH, without tools, so that it agrees with the pinned donor? |
| Author | `gpt-6.2-sol`, medium effort, by the Responses API without tools. It sees the [contract](../../../xinfer/policy/CONTRACT.md), the guide and library reference of XSH `ba7e3f2c`, and the donor's source. |
| Judge | [check.py](../../../xinfer/policy/check.py), in the offline container of the fixture gate. For `blocks` the oracle is the donor's own class at the pin. For `admission` it is a model written from the donor's source, because the donor's scheduler needs MLX. |
| Feedback | The checker's errors, or the first operation that differs on 12 public traces. |
| Budget | At most 6 rounds for each module and 5 dollars in all at list prices. |
| Acceptance | All 12 public traces and 40 fresh random ones agree in every row. Then a review reads the whole module for special cases, needless state and contract gaps. |
| Limits on the claim | Acceptance credits no ledger case. XINF-4 and XINF-5 stay closed, and their own closing sets and reviews decide. |
| If it fails | Keep the best attempt out of the tree, record why, and do not raise the budget. |

Nothing above this line changes after the first call.
