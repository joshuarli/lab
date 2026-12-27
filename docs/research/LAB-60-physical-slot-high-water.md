# LAB-60: Does physical-slot high-water cause real cold-branch overhead?
Status: in progress
Priority: P0
Effort: S

Actual XTS `expression` is 445 calls, 16.28% of summed exclusive site attribution
in LAB16 Tinyspy transpile and 19.56% diagnostics; a large branch-heavy function
with 178 line-leading let/var candidate declarations (lexical lower-bound
screen only, not actual compiler slots). Existing XSH lowering intentionally
assigns distinct dense logical slots, never reuses them across nested lexical
scope exit, and the runtime sizes value and ownership-scope arrays to full
function high-water. Ask whether unexecuted siblings inflate requested bytes
in matched existing-runtime controls, independently of scalar route, layout,
record clone, native compiler, stream or preparation behavior.

- Source audit exact XSH current and XTS profile/source pins, distinguishing
  disjoint lexical names from escaping captures and observable scope ownership.
- Exact wide vs compact unexecuted sibling branch controls, same record typed
  argument and recursive call shape, same arithmetic and hot source flow.
  Cold execution separate. Compare ordinary allocation requests and bytes
  at two call counts and two nesting depths. Scope/defer and overflow controls.
- Preserve real source call/lexical identity; no claim of actual physical slot
  count from source declarations. Existing pool may turn all allocation
  savings into a fixed-capacity effect, not a slope. If no material effect or
  no credible product opportunity, hold rather than invent a compiler.
- If meaningful, derive one narrow physical-slot/liveness verifier contract
  keeping logical checked IDs stable, not reusing resource/escape/debug-visible
  slots until lifetime evidence. No compiler build, no actual consumer edit,
  no timing/speed claim.

See [registration](../../lab/evidence/refresh/2026-12-27-lab60-physical-slot-high-water.md).
