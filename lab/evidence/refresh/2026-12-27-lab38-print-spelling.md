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

## Results

Exact prereg pushed at `537277b7f243cc8c3bb271b0b2343a812efc8dd7`;
syntax-only supplemental registration at
`e4ce70bfae7974edd2c352f278e1c1ff8797956a`.
All execution is released 4201 x86-64 Crabc only. No consumer/service,
model-authored program, external process, network or filesystem operation
from any synthetic program; no compiler build, product modification
or new author task.

### Exposed corpus: recurring correctable error, not evidence of excess grammar

26 checks: all 13 exact submitted programs exit2, all 13 exact accepted
programs exit0. All 15 original bare-print diagnostics still appear;
six submitted programs have only this code. Current message/spans and
source words are in
[bare-print-words.tsv](assets/lab38-print-spelling/receipts/bare-print-words.tsv).
Thirteen are bare bound identifiers, two are dotted field paths.
Observed words, preserving multiplicity:
`joined, m, fail_kind, text, msg, primary, leak, failure, c.text,
line, e.message, text, out, err, line`. All 15 emitted replacements
are the same argument text prefixed with $; no literal-only diagnostic
occurred in this selected author set. The accepted program contains a
direct print/eprint use of the suggested spelling at 11 of these 15
sites (four larger rewrites lack the matching line). This is descriptive
matching of existing source, not auto-fixing, causal repair isolation or
throughput measurement. All cited source digests and five present
service-module case hashes matched the registration; no service code
executed.

### Synthetic: existing compositional expressions work, but not a clean sole form

15 original checker invocations, two corrected composite checks.
Original composite pair was invalid format syntax, both corrected cases
check0 without any other change. Outcome for every other original case:

| Case | Status / meaning |
| --- | --- |
| unbound-word | 0, prints literal label |
| bound-word | 2, same bare word after binding is ambiguous; suggests $label |
| hyphen-word | 2, quote literal; suggests "alpha-beta" |
| dotted-literal | 2, suggests $report.txt even without root binding |
| bare-field / explicit-field | 2 / 0, suggests $row.name, explicit prints a b |
| quoted-literals | 0, prints exact report.txt alpha-beta label |
| list-shorthand/grouped/fstring | 2 / 2 / 2, display conversion rejects all three |
| record-grouped | 2, record display conversion |
| mixed-word / mixed-fstring | 0 / 0, exact byte-identical output |

The last two list spellings clarify the distinction between shared
command-mode splicing and the stricter print display operation. They do
not establish general command argv list semantics.

All seven accepted synthetic sources ran in both normal and forced
frames: 14/14 exit0, same stdout/stderr across both routes. The full
typed-value shorthand/grouped pair has identical stdout SHA-256
`13f5f57e9fb86d332c9cfe4b0cebf3b717e1c9a12695a0ba430e784487455610` and
stderr `51669608b058cd4615fdb4764382328661f49439cdbda39b836a45b1282789ed`.
Captured stdout (the second line has two spaces for an empty argument):

    42 a b 3 20 a/../b
    plain  7 true
    pad=0042
    mark 1
    mark 2
    1 2
    42
    --flush
    finished

Separate stderr is `a b 42\n`. The guarded print absent; actual
effectful argument order within stdout preserved. --flush is retained
exactly in both programs; quoted/grouped "--flush" is data, not modifier.
This does not establish cross-stream ordering or timing of inherited
flush visibility, nor child-output ordering (no child was run).
Mixed word / grouped f-string exact output `prefix=a b\n`, SHA
`ae144df3270780f7b3786928df92cebe87b4a09a082c1c6e57d2e8a217932ed4`.
A single f-string cannot generally replace print's distinct argument
contracts and special flush mode by mere substitution.

Lint attempts initially used an unsupported flag, `xsht lint --format
json FILE` (exit2, `--format requires --list`); no lint was performed.
Parent approved exactly one corrected read-only `xsht lint FILE` per
input (no fix). Both exit1 with warnings. Grouped composite: seven
`lint.command-value` for names/fields; one `lint.redundant-fmt-wrapper`.
Shorthand composite: three `lint.redundant-command-interpolation` for
the compound indexed/call expressions (suggest direct expression syntax).
Both share four prefer-const and one redundant-tail-return warnings.
Thus choosing grouping everywhere simply violates existing lint policy,
and choosing interpolation everywhere does likewise. No single *existing*
argument spelling is clean across the tested cases under the current
lint contract. This is consistent with SPEC 10.2, agent-context guide
and D08-adjacent SYNTAX-AUDIT: names/fields explicit $, complex ordinary
expressions directly where syntactically admissible, grouped expressions
where needed, and quoted/f-string text.

### Narrow diagnostic evidence

`print report.txt` emits structured fix replacement `$report.txt`
despite absent binding. No proposed repair was applied or executed.
The exact source branch chooses dereference based only on presence of
dot/bracket, not root binding. This is a diagnostic precision defect,
not an argument for accepting bare dotted words, lexical guessing or
silently substituting quotes. The bound-field counterexample preserves
the correct $ suggestion. Four exact/scoped issue searches and three PR
searches found no overlapping issue, two unrelated closed PR results.
Filed unclaimed [XSH #1715](https://github.com/laputa-systems/xsh/issues/1715)
as a minimal diagnostic-only follow-up. Require verified root/value
corroboration for a concrete dereference suggestion; otherwise explain
literal versus value intent without a machine-actionable wrong fix.
No product or guide changes.

## Decision

Reject a print-grammar reduction on this evidence. The frequent failure
is already forbidden and all actual selected corpus diagnostics recommend
the appropriate existing explicit value form. The grouped alternative
is semantically effective for tested values but conflicts with the
existing lint and cannot replace flush syntax by expression alone.
Unknown unbound bare words remain intentional literal behavior, so
interpreting every bare word as a variable would alter meaning based on
scope. Teach the existing simple compositional rule:
**names/fields as $ values, string literals quoted, ordinary complex
expressions directly or grouped as required, f-strings for text**.
This rule is essentially the current guide. No new syntax, permanent
global rule, blanket rewrite or language/compiler patch is justified by
the 13 exposed cases; a narrow diagnostic precision issue is actionable.

## Reproduction

[Assets](assets/lab38-print-spelling/) contain exact sources, initial
invalid and corrected fixtures, original selection digests, all status
TSVs, stdout, synthetic runtime stderr and lint diagnostics (only
disposable absolute path prefixes normalized; stage timing in lint
stderr is raw and nondeterministic). Raw SHA-256 ledger includes omitted
checker timing stderr. Archive checksum manifest digest
`36c6f1ba9166e6c3f71084ef63101ea6ecbe7409b8fbc755020f46d717da7717`
(105 entries; checksum verified).

Verify release binaries and corpus-selection hashes. For each case and
arm, private cwd with exact submitted/accepted source copied as main.xsh,
optional module svc.xsh as registered, XSH_MODULE_PATH=private cwd and
XSH_PREPARED_CACHE=off; run only xsht check --format json main.xsh,
30s maximum. For handwritten fixtures use the exact same filename and
checker in isolated private cwd, then run xsh FILE with cache off for
accepted controls alone, default and XSH_INTERNAL_TEST_FORCE_FRAMES=1.
Corrected composite sources are in corrected/; original invalid sources
are not executed. Read-only xsht lint FILE on the two corrected files
checks existing lint stance. Compare bytes/status or diagnostic code and
span, not nondeterministic stage timing. Never execute author programs.
