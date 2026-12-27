# LAB-186 continuation — accepted bounded token reuse

**Decision:** integrate the single-factor source-only common mini-VM compiler change subject to independent review; it clears the preregistered >=10% whole allocation-traffic materiality gate on all three selected existing cohorts. Keep the original standalone parser as a reference. This is not native compilation, a production XSH improvement, a portable source-token cache, a verifier or a hostile bytecode boundary.

## Recovery and source authority

Anchor `3c6cdecb6aca12a5df4953a96a2e4d95ab67af91`; `git diff ff1c53bb6eeadddf250bb59a54a3158da38ea423 HEAD -- lab/singularity/convergence/*.xsh` empty. Accessible workspace scan and remote branch check did not locate the previous coordinator's LAB186 candidate or raw baseline. The known previous attribution remains in roadmap; no duplicate baseline study asserted. This packet independently reconstructs the factor from the canonical code and the existing tracked WC10, Count32 and schema35 donor inputs. They are exact current archived input bytes, but the unavailable previous private raw prints cannot be compared.

The only production-in-Lab source edits are `control_parser.xsh` and `pipeline.xsh`. The outer lexer remains exact. A private view owns fresh outer-token provenance inside each `compile(source)` invocation, verifies exact token lexeme bytes/ordered positive spans, no omitted non-space/tab bytes, no premature EOF token, bounded complete function range, and rebases the existing tokens to the same local coordinates as the previous stand-alone scanner. No rerun of the lexer on a function slice, no source token reconstruction, no change to the standalone parser's lexer/refusal order; `parse_local_tokens` is an ordinary syntax helper, not a source-authentication API. The compiler accepts no external token list. The check-only test copy exposes the private helper for deliberate wrong-range/stale/omitted/EOF controls; this exposure is absent from the candidate.

## Actual correctness gates

- Exact released XSH4201fdd5 Linux x86-64 Crabc `xsh` and `xsht` digests checked; candidate source checker passes both files. Narrow lint baseline 12 warnings, candidate 13; new warning solely `lint.unused-export` for the retained standalone `control_parser.parse` oracle (the isolated two-file lint does not see out-of-module experiment calls). No suppressions or green lint claim.
- Every original prior cohort, **1,567 cases**, 35 independent A/B batch processes. Entire emitted Program JSON and summary stdout byte-identical; 1,301 successes, 189 runtime failures, two budget failures, 64 refusals, 11 explicit original holds; all 4,476 original execution-mode comparisons exact. No stderr, errors, skips added, or held cases promoted.
- A separate 77 existing source cases (WC10, Count32, schema35) and seven extra malformed-source controls: actual exact Program and all four complete execution-mode result/fuel records byte-identical in both normal and forced-frame processes. Seven refusals preserved exact `lexical` for malformed number/string, `declaration-boundary`, `frontend:statement`, `frontend:function-source-limit`, `frontend:function-token-limit`, `trailing-source`.
- All 1,574 sources across 36 batches, 4,668 actual function parse trees byte-semantic equal to standalone fresh-slice parser including local spans and refusal reasons. Each batch tests crossed function bounds, truncated last token, invalid negative/out-of-range index, stale changed source, omitted non-whitespace token, premature EOF, preserved comments/CRLF and malformed cases. These are private source-bound tests, not claims of validation of hostile serialized token metadata. Initial harness checker mistakes retained and corrected before running actual controls.
- Independent checker re-read all raw gzip receipts, recomputed digests and counts, and separately verified three real XSH runtime fixtures (CRLF/tab two-call 42, non-ASCII brace-bearing comment 7, arithmetic 15). Complete Programs and result/fuel rows matched both actual source outputs. Independent smoke ran before profile, bounded <0.51 s.

## Allocation economics

Plain runtime-stat process groups A1/A2, B1/B2, each compile-only or compile+cert execution, per exact input cohort. All 24 stdout exact, no stderr, tracking active. Means of A and B repeated metrics, percentage change. These are actual aggregate XSH execution allocation counters for the mini-VM workload (source preparation of the outer XSH itself is separate in report), not OS process heap or native product cost.

| Cohort | Arm | Requested bytes A→B | Bytes change | Requests change | Tracked peak balance change |
|---|---|---:|---:|---:|---:|
| WC10 | compile | 1,129,609,695 → 595,711,059 | −47.264% | −44.909% | +3.811% |
| WC10 | whole | 1,186,870,129 → 652,976,077 | −44.983% | −39.152% | +3.437% |
| Count32 | compile | 821,665,719 → 477,980,639 | −41.828% | −40.315% | +1.251% |
| Count32 | whole | 837,877,296 → 494,190,908 | −41.019% | −38.099% | +1.058% |
| schema35 | compile | 1,229,648,808 → 743,209,944 | −39.559% | −38.225% | +0.555% |
| schema35 | whole | 1,252,266,621 → 765,827,913 | −38.845% | −36.434% | +0.522% |

The small tracked peak-balance increase is explicit (for example WC10 compile 830,080→861,716 bytes; whole 919,184→950,772). It is an observed tradeoff, not exact retained-token memory or process RSS. A/A and B/B allocation byte spread negligible (<0.001%). Raw `runtime-stats` diagnostic CPU & wall phase observations recorded in receipts; shared host and non-interleaved traffic qualification do not support robust latency or speed claims. No native gain, production checkout, static product, actual full XTS/XLD or real allocator lifetime claim.

Separately measured source profiling (observer overhead not conflated with plain allocation totals): all 12/12 profiles complete, zero dropped/omitted calls, exact plain result output across arms. Selected A1→B1 compile-request bytes: WC10 1,129,475,020→595,574,152 (−47.2698%); Count32 821,468,110→477,780,498 (−41.8382%); schema35 1,229,807,940→743,285,224 (−39.5609%). `lex_flat` calls 70→20, 96→32, 236→108, removing exactly the 50,64,128 function-scanning calls; literal-specific calls remain. Verified view checks cost 1,775,800,1,034,248,1,680,384 allocated bytes across the three cohorts, respectively. Standalone parser calls replaced by exact local-token parser calls in each cohort. No changed semantics based on source profiling alone.

## Next

Independent reviewer disposition before merge. After this single factor qualifies, profile fresh dominant costs; LAB190 only if quote-prefix work materially remains in measured real source compilation. Do not reopen rejected scalar banking, projection materialization or literal-tape hypotheses. Advance real library coverage under the existing convergence owner. Keep actual production checker/native/XTS/XLD integrations separate and follow their current owners.
