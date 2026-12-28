# Direct scalar error payload: ordinary witness only

Owner #1773 actual merge4767efb0327aa7c9a0e529644ba4275719d82964,
native translatorfc7ab3127ff229f453116a6a3393836e4fcf342b and
runtime8a0f7e26e4ec1cbe0c55a340c926b7d902577d70. Source risk:
scalar()1505–11 uses element(expr, part(&ty)); element1551–69 stages
computed error base but calls rt.error_field(...), Result<V,Exit>,
then appends ?.int()/?.bool() directly on owned V. V954–55 exposes
associated constructors not receiver methods; actual receiver methods
on R1187/1196, V::borrow985. Generated case #1773 direct Str fields only,
scalar via pattern bindings; no direct scalar field compile evidence.
Prospective expected native textual shape only, not actual emission:
`let base = ...; let element = rt.error_field(base.borrow(), "value", At(...))?.int(); element`
(and .bool for ready). No source patch, actual native build or
claim of actual rustc rejection; no current native-lex binary found.

Use available independently SHA-pinned official release
35e375a971999a07faafd7267932d69277ee4d91, x86_64 Linux musl (older
than #1773; not actual new native compile). Its exact extracted xsh
and xsht match local verified archive/checksums. Witness is ordinary
two-arm family where both variants declare same Int/Bool fields.
Two direct reads, two computed receiver functions, no pattern
binding and no intrinsic .message. Independent handwritten expected
stdout 8 exact lines, exact status0 and empty stderr. Checker expected
status0, no stdout and one normal check-success stderr line; if any
checker refusal or runtime mismatch, stop preserve first raw,
no rewrite/retry/coercion. Real default and forced-frame env
XSH_INTERNAL_TEST_FORCE_FRAMES=1; no claim of observed internal route
beyond force configuration unless separate route witness. Prepared
cache off, isolated clean env/private HOME/TMPDIR, AS1GiB/30s per
process; no network, target system or host changes. Version gates
must identify pinned release. No release/CI/owner mutation.
