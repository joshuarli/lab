# LAB-13 typed failure sets: registered paper study

## Design (frozen before program inspection and execution)

Question and thresholds follow [LAB-13](../../../docs/research/LAB-13-typed-failure-sets.md) at lab `6287950d6b94ee05ef481804befccd6989f0022d`. No prototype, author calls, sealed tasks, production edits, or inference checkpoint.

- Hypothesis: coverage of known Result error families detects real late stops; exact inferred unions improve concrete caller handling. Disproved if all newly rejected matches are deliberate, or almost no sampled callers act differently.
- Source pins: XSH master `f23d8dd335403a39f7f0ddcffd64080f2a46a124`; XLD `d8d1005c52674a5239e265ba6b7322ba22965c69`; XSQLite `f50f29c5291853b6676bd9bda186119c62f99087`; Laputa `5693b592aa3eaf103e752047f32b6e991b625616`; usr `0b76e9fdc450376f1f9c1d41ab8eb5242b417c55`.
- Runtime: no exact master release in current release listing. Latest published prerelease `4201fdd5ccafb958839a81aa25558a671ed31d9c` static Linux x86-64 Crabc artifact; xsht SHA-256 `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`, xsh `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`. Reproduce P1–P5, positive/negative outcomes, then inspect pinned master and release checker for drift; do not label release observations master measurements. Source archive hashes appended to results.
- Coverage: inventory known-error matches in four source trees including tests; identify actual patterns and definition/use resolution; distinguish deliberate residual handling, real late failure, uncertain/unresolved. Derive rule for family, union, record, open Error; no existing wrong-program diagnostic relaxed, public signatures remain explicit, cancellation visible. Report any incomplete coverage honestly.
- Inference sample: after coverage, before inspecting sampled callees, preselect five real explicit/broad Error caller programs in Laputa/usr using deterministic path/name order across the two repos, prefer complete in-repo caller-to-callee chains, exclude tests/fixtures/generated/vendor and unresolved external-only chains; freeze identities in append-only results before reading their callee error sets. Trace at least two levels, host operations included, compare conservative exact set with best current XSH rewrite. Treat plain Error as open unless checker proves finite types; do not equate known origin descriptions with a closed type.
- Budget: paper source+five test cases and necessary focused controls only, zero model calls; five caller programs maximum, no prototype. Stop after coverage if it settles coverage independently. If source/host access or inventory fails, report inconclusive rather than extrapolate.
- Decision: at least one real unhandled error and one-page rule -> recommend coverage RFC; if all deliberate reject statement change and decide P2/P4 independently. At least two of five callers would act differently AND no public set exceeds five -> recommend prototype for subsequent owner decision; otherwise retain widening and explain. Inconclusive evidence is not a pass. Outcomes adopt/refine/defer/reject/inconclusive, no merge authorization.

## Results

Pending.

### Coverage first-pass and inference sample registration

The published P1–P5 results reproduce the reported outcomes; actual P3 reaches a late match failure. The direct checker files `pattern.rs`, `stmt.rs`, `expr.rs`, `infer_return.rs`, `callable_application.rs` and SPEC are byte-identical in pinned master and the published 4201 source. A native-highlight-assisted lexical screen shortlisted 8 possible missing-fallback groups across 6,165 screened match groups, 2,116 regular .xsh files, with 18 unresolved files and no typed exhaustive-coverage proof. The shortlist includes 4 complete XSQLite success-enum matches, two actual whole-result binding catchalls, one false match head, and one deliberate Laputa test trap. This does not establish a production failure. Detailed follow-up classifications and limitations below.

Preselected five explicit broad Error functions (distinct programs, before reading their failure sets) by source path order among production code or actual release automation with a caller/host chain, three Laputa/two usr; bridge labs/test helpers excluded. Identities frozen here before call-chain examination:

1. Laputa `build-installer-common.xsh:4 arch_envs`.
2. Laputa `build-installer-image.xsh:495 profile_bundle`.
3. Laputa `ci/changes.xsh:204 passed_on`.
4. usr `host/alpine/continue.xsh:40 unmount_below`.
5. usr `host/alpine/continue_state.xsh:106 read_state`.

If a chosen case lacks a second in-repo call level, follow the actual intrinsic/host leaf and record depth limitation instead of silently replacing it after seeing the result.

### Reproduction and source receipts

All revisions are explicit in the registration. Codeload tar.gz SHA-256 values:

| Source | SHA-256 |
| --- | --- |
| XSH | `d3b42c09c1ac0a38f31a5459f8dde33eecdc7b4f589a8f1c26676044aef89603` |
| XLD | `73cf1f2fe8e42edd12dab73af03613ace2425e09cc538887c8eaff4cd4e8a648` |
| XSQLite | `c2e1e48df6dc4ab741b60188e26999a92b4c58455dcfadce47ca2ef5ba541849` |
| Laputa | `2ba1239c33e1fa48c89de83e72d6e5bb8d16c839bc2d91adf871bde5b8da913c` |
| usr | `ddd7036bbe9564b57780947a7a9750ad173c8ef9f670cca25d5e20e3ba458892` |

Use the published Linux binary from the registered release; verify both binary SHA-256 values. Set `XSH_PREPARED_CACHE=off`. For each program put the declarations and one program from LAB-13 in a file, then run `xsht check Pn.xsh; xsh Pn.xsh` (run only accepted programs). No model calls or hardware benchmarks. Check exit 2 means checker error; run exit 3 is a runtime error.

| Program | Actual check rc and diagnostic | Actual run |
| --- | --- | --- |
| P1 | 0 | 0, stdout 1 |
| P2 | 2, `check.match-value-exhaustive`: missing Err; note says patterns inside Ok/Err do not count | not run |
| P3 | 0 | 3, `match-no-arm`, no stdout (actual CacheE.Miss) |
| P4 | 2, `check.pattern-type`: error variant pattern does not match value type | not run |
| P5 | 2, `check.type-mismatch`: expected Result[Int, Union[NetE, CacheE]], found Result[Int, Error] | not run |
| P1 with fetchit(0) | 0 | 0, offline |
| P3 with both(0) | 0 | 0, net |
| P2 with nested Err(e) => match e, separately enumerating NetE.Offline/Rejected | 0 | 0, stdout 1 |
| P1 plus `return Err(NetE.Rejected(status: 403)) when x == 2` immediately after the Offline return, fetchit(2) | 0 | 3, match-no-arm |

Important correction: P1 as registered does not actually fail; its original fetchit can only construct Offline. The last control (SHA-256 `29abeddb50cf08245c719095c831dbcaa5cc9ad70dac075805153ec2ab911549`) adds the other declared variant, showing why a future producer change matters. P3 already reaches its missing arm without modifying the producer. P1–P5 input checksums respectively `1f41cb052185c46cc18eb459313e9c9d0b0fa6f83dc6848f966645828f8a536b`, `577a4dc7b70dcba5c578818b3dd8b61119418cb8869ac46e8a64f1138da3d82c`, `306516690389248e8eecad4a7b347dc4de1f5d6be4dfa334282608d72488ce1a`, `c0036ce6f272a6ab03e49244dafd6f9bee4ec212e6565ed91a6ca6c9c2258e9a`, `b0765b24e82f0c152193f779f635641fd96c44bd92d2abdca04616ebf420f898`.

No release at master f23d8dd was available when registered. The relevant files are byte-identical in master and 4201 source: `src/sema/check/{pattern,stmt,expr,infer_return,conversion}.rs`, `src/sema/callable_application.rs`, `docs/SPEC.md`. In particular:
- `stmt.rs:2608–2670`, `patterns_are_exhaustive_arena`: top-level Result requires both constructors, but partial nested patterns never combine. `pattern.rs:1289–1404`: statements enumerate unions, enum and nominal error families, explicitly not Results. Union members are checked by type tests, not variant decomposition. `pattern.rs:1408–1442`: value-match error explicitly asks for catchall. SPEC §6.10 (lines 2799–2831) expressly excludes Result from statement enumeration; this is documented behavior, not a forgotten diagnostic.
- `pattern.rs:666–680,1115–1131`: error variant admissibility accepts broad Error, exact family/variant and unknowns, not Union even if the variant belongs to a member.
- `callable_application.rs:155–191`: identical types survive; variants in one family join to that family; unlike families widen to Error. `conversion.rs:202–246`: recoverable conversion propagates Type::Error.
- SPEC lines 4530ff and 4578ff preserve explicit public Result error annotations. `fail` with a message constructs a plain Error (§4.10, §8.6); wrapping adds a cause, not a different outer identity. Cancellation is not captured by ordinary `try` (SPEC §8.8); do not treat interruption as recoverable failure or add a blanket swallow.

### Coverage rule (paper, not shipped)

For a **value** match, replace the shallow pair-of-constructors rule only for known payload types with a compositional *proof* that each reachable constructor is covered. Check both Ok and Err payloads independently. Catch-all binder/else works as today. Guarded arms count only as possible matches, never as exhaustive. Group/alias/alternation preserve coverage; literal/subrange tests cover only their actual values.

- A single nominal family: union the unguarded variant patterns and accepted facet tests. A variant is covered only when every payload is accepted by a pattern, e.g. field binders/wildcards in well-typed record fields. A literal field test is not exhaustive. A known enum or known single variant follows the same rule. Reuse existing direct family checking rather than introduce a new failure channel.
- A union of families: each constituent must be covered separately, either by an unguarded type test that accepts it or by complete variants of that particular family. A qualified variant of an actual member is admissible and narrows only to that variant. Reject variants not in any member, ambiguous unqualified names, impossible fields, wrong payload types. Do not widen a union to Any to accept the pattern.
- Plain structural record: an unguarded structural pattern covers the record only if all required field patterns are irrefutable for its checked type. Optional/missing fields or discriminating values must remain partial unless the checker has a proof. Arbitrary combination of overlapping record predicates is not in scope; use the existing binder/explicit catchall when unsure.
- Broad Error (including a union with an open Error member): no finite list of families, variants or facets is exhaustive; require an unguarded catchall for the residual values. Facets are not new nominal families. Preserve cause, payload and status identity. Do not normalize cancellation into ordinary success.
- A statement match over Result is **not changed by this study**. A future explicitly justified proposal can require the same proof for a closed error type and make intentional assertion/termination explicit; broad Error and intentionally partial ordinary statements keep today's rule. A deliberate residual trap is `Err(other) => assert false, f"unexpected error: {other.message}"` (for error values, not arbitrary records), or `else => fail ...` when propagating a failure is the declared contract. Do not insert an empty residual arm or broadly catch and ignore errors.

This removes SPEC's categorical statement that nested patterns cannot establish constructor coverage for value matches, replacing it with the payload proof; replace the diagnostic note with the actual missing variant/member, or say why a catchall is necessary. P4's applicable-pattern rule changes only for provable union membership. Leave the statement exception in SPEC, no second syntax, no effect row, no new public inference rules. This is a proposal for a focused RFC refinement, not an accepted checker implementation. Formal/negative cases needed before coding: false guards, unknown single variant, sibling/no-member variant, partial fields, facets mixed with residual Error, success nested enum, union containing record, cancellation/defer propagation unchanged. P2 already has a correct nested-match spelling today, so this alone does not establish author improvement.

### Fleet screen and classifications

Used the pinned release's `xsht highlight FILE` JSONL tokens, checked concatenated text equals source, masked comment/doc-comment/string/path/regex/interpolation spans, grouped balanced delimiters around candidate direct Ok/Err pattern arms followed by `=>`, `if` or alternative `|`, associated a preceding match keyword at the same delimiter depth, and manually inspected groups lacking simple unguarded binders or else. This is a **lexical screen**, not type resolution or a proof of completeness. It deliberately overselects value constructions and can miss unusual nested/multiline expressions or inferred known error types. Independently cross-checked line-leading qualified/leading-dot/type-test Err pattern candidates (121 hits, 117 inside screened groups, 4 body constructors mistaken for arms); manually screened the 18 unresolved files for these forms (none actual direct selective pattern in that supplementary scan). No claims of exhaustive typed inventory or safe fleet-wide rollout follow from these counts.

| Repo | Regular .xsh files | Screened groups | No obvious binder/else | Unbalanced lexical scan |
| --- | ---: | ---: | ---: | ---: |
| XLD | 230 | 330 | 0 | 1 |
| XSQLite | 211 | 2123 | 4 | 13 |
| Laputa | 1046 | 787 | 2 | 0 |
| usr | 629 | 2925 | 2 | 4 |
| Total | 2116 | 6165 | 8 | 18 |

Laputa has 30 .xsh symlinks, not counted as distinct regular source files. The eight shortlisted identities (paths relative to their source pins) and manual findings:

| Match | Disposition |
| --- | --- |
| XSQLite `tests/fault/campaign.xsh:738` | `rec.result: Result[RecoveryOutcome, failure.DbError]` from journal.xsh:58, all three success-tag variants (Absent/Cold/Recovered, :23), unguarded Err binder. Not a missing error. |
| XSQLite `tests/io/journal_reference.xsh:223,271,348` | Same declared type and complete match at each of three sites; no new error gap. |
| Laputa `guest/asterinas/dhcp/server-script.xsh:17` | Scrutinee is mode:Str; Ok expressions are arm bodies. False positive. |
| Laputa `tests/system/network_policy_kernel.xsh:352` | Known `Result[Request, ChangeFailure]` from XSH core/lib/net_state.xsh:477; family Refused/BadLifetimes/Unencodable/Transport at :110. This test deliberately expects Unencodable on AddRoute with unsupported attributes, asserts false for Ok, and deliberately hard-fails on any other error by no matching arm. Request's AddRoute path has no address lifetime check and maps encoding failure to Unencodable. Not an unexpected production failure. If explicit residual wanted, use `Err(other) => assert false, f"unexpected route error: {other.message}"`; preserves test-failure intent, improves error message. No fleet edit performed. |
| usr `tools/subagent-bridge/src/campaign.xsh:236` | Refused gets explicit operational handling; `settled => settled` is unguarded whole-value catchall, preserving other failures and cancellation behavior. |
| usr `tools/swarm/src/host_git.xsh:48` | Timeout translated to late; `outcome => outcome` is whole-value catchall, and captured signature says Error. |

Supplementary scan's 18 files: XLD src/codec/zstd.xsh; XSQLite dev/replay/run.xsh, src/api/pragma.xsh, src/catalog/create.xsh, src/fts/sql.xsh, src/rel/dml/{conflict,foreign_key,trigger}.xsh, src/rel/row_expr.xsh, tests/catalog/{native_test,reference}.xsh, tests/cli/protocol.xsh, tests/io/journal_format_reference.xsh, tests/rel/functions/scalar_reference.xsh; usr dotfiles/mail-test.xsh, host/alpine/upgrade-test.xsh, tools/code-mode/bench/fx_workloads.xsh, tools/sync/xsh_tools_kit.xsh. Four independent regex false hits in usr tools/subagent-bridge/src/{bridge_access,lane_git,worker_routes}.xsh and tools/usage/src/usage.xsh were `Err(Family.Variant(if ...` constructions rather than arm patterns.

No demonstrated genuinely unhandled error in production from the screened fleet. The one newly missing known-family pattern is a deliberate test trap. P3 and P9 are genuine *fixture* late errors, not fleet discoveries. The registration's criterion for coverage RFC based on a real fleet gap is not met; because the screen is lexical rather than checked AST type-aware, the claim that **all** candidates are deliberate is also not established globally. Record no statement enforcement recommendation and narrow the independent P2/P4 proposal; reopen for a typed full inventory or a real production failure.

### Five frozen inference traces and paper rewrites

Use the published `xsht api --format jsonl method:Path.exists method:Path.is_file method:Path.read_text api:fs.stat api:json.decode api:env.get` to verify actual error types. All six have explicit broad Error result, unlike the concrete ProcessError of run.capture (SPEC §12). Count type families, not diagnostic kind strings or error messages. Open Error dominates a union with known families. These are conservative contract-level sets, not claims that each possible error is reachable in every invocation. No hardware commands, GH calls, filesystem modifications or installer actions executed.

| Frozen function; two-level path and sources | Failure set and concrete caller behavior | Proposed exact-set spelling compared with current |
| --- | --- | --- |
| **Laputa arch_envs**: caller build_installer :28 propagates `arch_envs(...)?`. arch_envs :4–19 calls installer/host.xsh:47 installer_target_esp_mib -> :5 installer_env_value -> env.get(name) (Error discarded via ??). The size text conversion `as Int` propagates broad Error by conversion checker, e.g. parse-int at runtime; other environment values also use fallback. | Open {Error}; one known origin, not an enumerable type set. Caller must stop on invalid size; neither family discrimination nor different recovery warranted. Cancellation remains outer. | `proc arch_envs(...) -> Result[Record, Error]` remains the best legal form. Omitting private signature with exact inference still yields Error. To give a named InstallerSizeError would need an explicit semantic translation in host helper, not inference. |
| **Laputa profile_bundle** :495–507 -> system/build.xsh:38 outputs -> :33 qmp_socket_path (pure path/hash operations). Separate guard uses Path.exists/is_file (both Error, implicit propagation); missing artifact explicitly `fail` message (plain Error); optional EFI existence similarly Error. Caller at :633 has a build-store defer and propagates failure. | Open {Error}, at least filesystem lookup and authored missing artifact origins, indistinguishable statically. Caller aborts while releasing build lease; partial fallback risks invalid installer. | Keep `Result[ProfileBundle, Error]` and `let bundle = profile_bundle(root, profile)?`. Current and proposed inference have identical fallback; explicit typed MissingArtifact could carry a path, but changes API and is not generated by inference. |
| **Laputa passed_on** :204–208 -> api :197 -> run.capture gh api (ProcessError), guard explicit plain fail for non-success, then json.decode :204 (Error per API even if concrete codec family at runtime), .require(RunPage) (Result[T, Error] by SPEC), pagination completeness plain fail. Success transformation run_of :156 -> outcome :151 is pure; newest_passed :161 pure. Caller basis :224–227 maps any Err to RunEverything(LookupFailed(message)). | Open {Error, ProcessError} collapses to Error; diagnostic origins command start/exit, decoding, schema, pagination (and possible authored command diagnostic). Caller already chooses safe conservative full CI when any lookup invalid. No different action; exposing exact ProcessError without changing open Error would not remove need for catchall. | `match passed_on(...) { Ok(passed) => if passed { Since(tip) } else { RunEverything(TipNotPassed(workflow)) }; Err(failure) => RunEverything(LookupFailed(failure.message)) }` unchanged. An explicit union is open, no coverage gain. |
| **usr unmount_below** :40–45 -> mount_points_below :20–38 -> prov_sys.xsh:112 text_or_empty -> :106 read_text -> :78 kind_at -> fs.stat (Error; NotFound/ENOTDIR mapped to missing by absent :73) and Path.read_text (Error). umount run.capture propagates ProcessError. Caller reboot_machine :67 propagates before later sync/restart. | Open {Error, ProcessError} collapses to Error; filesystem lookup/read/UTF-8 and process error families. Caller must not restart on inability to unmount or inspect mounts. Distinguishing timeout/NotFound is not automatically permission to proceed. | Keep `unmount_below(root)?` and `Result[Unit, Error]`. To report finer reason use explicit operation/cause at the point it fails, already possible. |
| **usr read_state** :106–122 -> fs.stat directory/file failures translated by invalid :49 to StateError.Invalid; invalid ownership/kind/mode same. Raw Path.read_text()? still Error. parse_state :87–96 -> json.decode/.require_exact failures translated to StateError.Invalid; validate_state :58–77 -> prov_tasks.normalize_skips pure, validation failures StateError.Invalid. Outer StateError thrown through helper declared Error. Public caller resume_phase :166–173 disables service and reports failure for any Err; other callers xfs_stage:177 and continue:94,198 propagate. | Actual origins {StateError.Invalid, Error from read}; conservative type open Error. Public exact finite set cannot be shown because Path.read_text returns open Error, and current helper/public signatures are explicitly broad. Caller disables service on all unsafe/unreadable state; no distinct safe recovery. | Best today and under inference is `export proc read_state(location: Path, expected_uid: Int) -> Result[State, Error]`. Existing typed alternative `invalid -> StateError`, translating read failure with `Err(.Invalid(...), cause: failure)` in a written family return, would deliberately change outer identity; owner/API change, not lossless exact inference. |

The proposed forms are intentionally unchanged where an open member dominates. This is a meaningful negative result, not an omission of rewrites. The paper traced error families through private calls and host operations; named origins (e.g. parse-int, permission, invalid UTF-8) are not necessarily distinct closed types, and source contracts must not be strengthened silently. No public set bound established; 0 of 5 current callers would act differently. Exact union information could still be useful in **pure** genuinely closed composition like P5, but these real broad-Error samples do not support a production or experimental-toolchain implementation now. It would be worthwhile reopening when host contracts become typed and two real callers need differential handling without changing error semantics.

### Decision

**Refine** P2/P4 only as paper-level potential independent RFCs; keep current statement behavior pending a real fleet production gap and checked typed inventory. **Reject** the inference prototype under LAB-13's registered threshold (0/5 changed actions; open public set). No public API, XSH source, or consumer pin changed. No model/agent gain claimed. The five source-based cases and old checker tests do not replace a fresh toolchain qualification; if reviewing P2/P4 for implementation, reproduce against an exact future current release and check all negative controls. A future full typed inventory should be generated from checked Result scrutinee types and recursively irrefutable arm facts, not from prose or regex; scope separately rather than quietly making this screen a completeness proof.
