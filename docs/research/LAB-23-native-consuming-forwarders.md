# LAB-23: Can consuming-forwarder inference remove native XTS cursor copy/update traffic?
Status: running
Priority: P0
Effort: M

## Summary
Extend LAB-15's result toward a higher-value actual XTS path. Study native cursor wrapper ownership separately from the admission blocker in `scanner.scan_word`. Receiving owner: XSH native compiler. This is research only, not a new product integration lane.

## Motivation
On the frozen actual XTS Tinyspy source7 interpreter profile, `scanner.scan` 3,913 calls/88.904 ms exclusive and `parser.expect` 1,780 calls/9.845 ms are meaningful paths. The native compiler already has Record `taken()` for direct copy/update, but not transitive consumption through forwarding wrappers. `expect`, `expect_token`, `expect_syntax` can return the original cursor or forward it once after scalar/borrowed field reads. Actual `name_token` requires the old token (`reserved_use(scanner.scan(state), state)`); this is a non-negotiable retained-state negative. Native scan still refuses from `scan_word`'s checked nested compound integer update.

## Design
- **Hypothesis and disproof:** a narrow two-field typed `Int += Int` store admits the actual blocking scanner root while preserving checked arithmetic and nested COW; then a separate forwarding-summary analysis identifies sound consuming branches without dropping snapshots or confounding admission gains. Refuse unsupported paths, invalid shape or uncertain ownership; reject any semantic divergence or no actual improvement.
- **Scope:** first, admission only (`s.context.escaped_keywords += 1`, no generic path/checked constraints, no ownership edits); second, investigate consuming-forwarder summary and real call-edge last-use on pinned fresh full XTS. No production edits, no new runtime allocator/record layout, no heavy competing builds.
- **Inputs/method:** [registered design](../../lab/evidence/refresh/2026-12-27-lab23-native-consuming-forwarders.md). Profile actual current unmodified consumer when resource queue allows; explicitly distinguish frozen old evidence from current source. Independent negative controls cover original snapshot, old token, lookahead, branch crossing, fault and interrupt/poll/cleanup. Native proof only with actual linked witness, not emitted coverage alone.
- **Budget/decision:** bounded source/fixture/analysis now, no shared core build while LAB-14 integrated qualification active. Admit only if tests and actual unchanged package confirm; ownership benefit requires separate matched allocation evidence on real consumers. Defer or reject when exact block remains, not a speculative promotion.

## Alternatives considered
Generic assignment-path rewrite and new record representation are out of scope; LAB-14 and LAB-19 own related work. Existing record `taken` and verified COW are the starting point, not targets to replace. Interpreter Bytes handover already handles its intended exact shapes; do not count its work as new.

## Open questions
Live XTS main matches previous pinned source and frozen profile. Exact B .rmeta unavailable; resume compiled experiment only with recovered exact metadata or an approved shared core build. Full scanner admission may expose additional refusal after nested store; stop and record it if so rather than broadening the patch.

## Decision
**Defer admission; refine source hypothesis.** [Result](../../lab/evidence/refresh/2026-12-27-lab23-native-consuming-forwarders.md#result-defer-admission-refine-source-only-ownership-hypothesis): exact narrow guarded source patches and independent reference controls prepared, but bin-only link stopped because exact B full metadata no longer exists (`rlib` has metadata stub). No candidate native admission/execution claim. Actual current XTS source screen identifies 5/3/3 conditional forwarding paths, 212/13/0 direct same-slot wrapper sites, actual retained-state negative refused. Typed normal/fault/interrupt/cleanup CFG proof and real full XTS allocation evidence needed before promotion. Resume only when exact prior metadata or approved shared core is available.

The [next actual-consumer gate](../../lab/evidence/refresh/2026-12-27-lab23-native-consuming-forwarders.md#next-actual-consumer-gate-design-only-no-new-run) pins the existing scanner/parser cases, whole typed cursor and numeric escape witnesses, real retained-token negative and typed CFG controls. It explicitly separates admission baseline from ownership effects and leaves unready signal/native cases unqualified.

One approved exact metadata-only recovery subsequently produced a different stable version hash from the original B rlib stub and was rejected. No further link or retry; the larger-host clean build is the next viable native gate.
