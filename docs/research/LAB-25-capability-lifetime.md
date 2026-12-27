# LAB-25: Can existing rooted capability ownership replace manual cleanup?
Status: completed
Priority: P1
Effort: S

## Summary
Can agents write simpler, safer local publication and cleanup using existing
FsRoot/RelPath/with/scope ownership rather than boilerplate close calls and
ambient paths? Decide whether the fleet needs a clearer guide and a narrow
tooling correction, not a new language construct. Receiving projects:
XSH and relevant usr/Laputa callsite owners.

## Motivation
Actual current usr lock and ownership writers manually register a deferred
FsRoot close, while workflow-lint already uses an explicit resource scope.
Current Laputa local immutable publication allocates a rooted temporary
directory and separately registers removal of its host Path. XSH already
owns temporary-root identity and releases it at lexical exit; ordinary
cleanup drops release errors while with or explicit defer can expose them.
An unqualified style rewrite may therefore alter authority, release failure
or deferred ordering instead of simplifying safely. The current redundant
close linter has an apparent proof gap for temporary-root path-derived
aliasing. The [registered study](../../lab/evidence/refresh/2026-12-27-lab25-capability-lifetime.md)
pins actual callers and the exact XSH source/lint implementation before tests.

## Design
- Hypothesis: a small decision rule differentiating ordinary owned resource,
  checked release and path-derived authority suffices for these real
  patterns. Existing typed capabilities preserve value/error/cleanup
  semantics only when the intended release policy is explicit.
- Test exact published XSH normal and forced frames, exact xsht lint output
  and its fix on copied hand-written fixtures. Compare success/failure,
  local file bytes/mode, replacement identity, primary/secondary diagnostic
  and cleanup order in disposable private scratch only.
- No external processes from fixture, live publication, existing fleet file
  changes, production code, new compiler, author calls or sealed tasks.
- Follow the [pre-registration](../../lab/evidence/refresh/2026-12-27-lab25-capability-lifetime.md)
  for exact inputs, hard gates, negative cases and decision.
- A reproduced lint ambiguity is a narrow owner-facing bug report, not
  permission to change production or weaken the language's release contract.

## Alternatives considered
A new borrow checker, effect syntax or generic capability framework is
premature. Blindly deleting close defers confuses ordinary cleanup with
observable release failures; making every resource a with scope also changes
error semantics. Preserve the existing mechanisms and test whether a
decision guide plus precise diagnostic is enough.

## Open questions
Whether the runtime/lint behavior reproduces the source hypothesis;
whether release failure differences justify a narrow lint report;
whether simple typed resource operations preserve intended caller semantics.
No claim that safely confined code must never use a host Path for an external
tool; the distinction is which identity grants publication and cleanup.

## Decision
**Refine** existing guide; reject unconditional deferred-close deletion and
ambient path removal for a rooted temporary directory. Fifty-eight actual
normal/forced interpreter runs plus exact lint/fix/check controls and
independent fresh replay establish the ordinary/checked release distinctions.
An actual auto-fix erases an observable temporary-root release error:
[XSH #1712](https://github.com/laputa-systems/xsh/issues/1712), filed
unclaimed with complete confined repro. See the
[actual result](../../lab/evidence/refresh/2026-12-27-lab25-capability-lifetime.md#result-2026-12-27-utc).
Existing primitives suffice for the bounded patterns; no new lifecycle
syntax, production edit, live publication or performance claim. Reopen
for actual unmet receiving-project authority/lifetime demand, not generic
capability speculation.
