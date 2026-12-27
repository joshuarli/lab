# LAB-38 preregistration: print spelling, not a language rewrite

[Task](../../../docs/research/LAB-38-print-spelling.md).
Registered before this study's checker or runtime invocations.

## Hypothesis and disproof

Existing explicit expression arguments may be a compositional canonical
teaching form, but bare-name rejection is already policy: current command
mode shares shell-like literal words, explicit values, interpolation and
postfix guards. Eliminating syntax must not change value conversion,
output joining, literal interpretation, effect/argument order, diagnostics,
or the inherited-vs-buffered flush distinction. If grouping a simple
bound value is already considered redundant by lint, recommending
grouping exclusively would conflict with the current style contract.
Choose subtraction only if an actual accepted surface can disappear and
the remaining form is clean and semantically equivalent; a guide/diagnostic
recommendation alone is not a language reduction.

## Frozen inputs

- Lab master `1e9791913a66309e99ad95235858e4bde39a39d0`. Historical
  release-f0c70648 exposed corpus JSONL SHA-256
  `3099c9bc3b936558fd0427b1c84aac7f11a173f7a55d08401dc716214ad59778`;
  cases.json `5085e00f8ba4695549cd76147ccc6f1409b1d0976e8410a0e635c509bd07e7b8`.
  All 13 programs with this historical code out of 409 rows, 15
  diagnostics including six programs rejected solely by this code.
  [Manifest](assets/lab38-print-spelling/corpus-selection.tsv) fixes all
  26 submitted/accepted input hashes and each existing associated module
  hash, or '-' for no service module (as in existing corpus replay).
  Replay exact files as checker-only, not an attempt to repair authors'
  programs; no runtime/service/model use.
- Exact released Crabc x86-64 XSH4201
  `4201fdd5ccafb958839a81aa25558a671ed31d9c`,
  xsh SHA-256 `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`,
  xsht `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`.
  Current master observed `75b973873fea4edfd4eb70dc80312e488b6de7d9`.
  Release and current blobs identical for parser command
  `87fe9201b65fa544f842a992cf082ba96d7e7791`, checker command
  `cfc9d39d1795622edf54f07793eec6323c205b79`, lowering commands
  `3c746c2878845826bb3b45be66f7f51aec8dee2c`, agent guide
  `5cfe2ac67d3f588acadcc248584da38b3a21225b`, SPEC
  `87451d5087f31484f99752149397312b863c1f1e`.
  Current lower.rs and explicit_run.rs changed since release:
  `bafcc23fbeec11658d5a0a65bc757adfe79a6069`,
  `f8593c9133949c471f964c4cf195a129b5ee6aa2`; actual retrieved
  step_print still processes argument continuations before sink/flush.
  Execution claims are only for released pin.
- Current XTS main `da7241273b4f8fc5f8f86f0f6dad70dd20646851`,
  src/xts.xsh blob `13474daa4c91eaf136684087bd914fceeab1c8e4`:
  real diagnostic codes, usage, bundles via $ and json.encode via grouping,
  diagnostic formatted f-strings and literal messages.
  Current XLD main `9b7e453af5d6bd67caeac95f2844f2ce56d0f59d`,
  src/io/report.xsh blob `39bbb14d644543d8127171a54cfcf4bcfe841323`:
  grouped text with newline-sensitive stdout report and file alternatives.
  Source-only evidence; no consumer execution or rewrite.

## Controls and acceptance

1. For all 13 exact exposed submitted/accepted pairs, run cache-off
   `xsht check --format json main.xsh` with task module as svc.xsh if
   present and XSH_MODULE_PATH private root. Report exact current counts,
   diagnostic messages/spans and literal source words; distinguish old sole
   vs multi-code failures, accepted/rejected, and changed programs.
   Do not apply any fix or judge correctness/author throughput.
2. Handwritten syntax controls under
   [synthetic](assets/lab38-print-spelling/synthetic/). Check against
   released xsht, with expected rejection of bound-word, hyphen-word,
   dotted-literal, bare-field, list-fstring and record-grouped.
   Expected acceptance of unbound-word, explicit-field,
   quoted-literals, explicit-shorthand/grouped and mixed-word/fstring.
   List-shorthand and list-grouped are discriminating checks: SPEC's
   command argument splice discussion might not apply to this print
   display operation; record exact status without forcing an oracle.
3. Only for valid synthetic cases run normal and forced frames
   (XSH_INTERNAL_TEST_FORCE_FRAMES=1), cache off, private cwd, no
   external files/processes/credential access. Compare exact status,
   stdout and stderr for shorthand/grouped and mixed-word/fstring;
   registered paired output must remain equal, including typed scalar
   and path values, literal empty argument spacing, formatting, order
   of effectful mark invocations, guard and both output sinks.
   Preserve exact original --flush modifier for both groups, compare
   quoted/grouped literal --flush; determine actual captured byte order
   without assuming inherited buffering semantics. Unknown bare word
   must print literal label, quoted literals same bytes expected.
   Do not execute invalid controls. Run xsht lint (read-only, not fix)
   on the two explicit paired sources to expose redundant parentheses
   policy. No host child run, file mutation, or external side effects
   are needed. No failure semantics inferred beyond controls.
4. If fixture syntax itself is invalid, preserve it as such and stop
   affected comparison; no unregistered repair or semantic relaxation.
   Max 26 exposed +15 synthetic checker, up to 24 tiny synthetic runtime
   arms, 2 lint; 30s per invocation, 5 CPU minutes total. No build,
   dependencies, author program, guest, model or sealed tasks.

Decision: reject subtraction unless a demonstrably redundant existing
accepted surface has a clean faithful supported alternative and not merely
another spelling that lint discourages. Inference or permitting bare
bindings would introduce semantic/scope ambiguity and is outside scope.
If actual current diagnostic offers an unsafe suggestion for a literal,
classify separately, no product changes.

## Supplemental syntax-only registration

Both initial explicit composite fixtures rejected before checking due to
an invalid padding format spec `:04d` (parse.fmt-spec; only `:>N`,
`:<N`, or `:0N` supported). Neither was executed. Preserve initial
sources and diagnostics and permit a single replay of precisely the two
corrected inputs: `:04d` becomes `:04`. This does not change the
paired semantic oracle or sample. No other changes/retries.
