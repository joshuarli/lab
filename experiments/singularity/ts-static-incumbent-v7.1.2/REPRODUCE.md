# Reproduce the separate official TS static/runtime qualification

Verify `BUNDLE.sha256` and `receipts.sha256`, extract into fresh isolated
work. Archive contains inert source, JSON and raw receipts (0644). No
compiler archive or executable, runtime binary or installed dependency
is included. Verify `PUBLIC-RECEIPTS.sha256`. Original frozen
`INPUTS.sha256`, `COMPILER-MEMBERS.sha256`, `RECEIPTS.sha256` and original
hold receipts remain intact for provenance. `NORMALIZATION.json` binds
original and normalized hashes for five receipt JSON files and one
controller path literal; only private absolute command/cwd or Node path
tokens were replaced (`<SCRATCH>/`, `<PINNED_NODE>`). All source, fixture,
expected, config, emitted JavaScript, diagnostics and stdout bytes are
unchanged. Verify original receipt hashes except the normalized files,
whose new hashes are bound by the public manifest. Original INPUTS
controller hash differs only for that normalized Node path literal.

Use the exact official Microsoft TypeScript v7.1.2 release asset and
archive SHA256 in PREREG.md; check its byte size/hash before path-safe
regular-only extraction under `compiler/`, and verify all
`COMPILER-MEMBERS.sha256` entries, including the native executable.
Restore the pinned Node v24.24.0 binary using its exact SHA256 in the
prereg. Place actual absolute Node path into the single `<PINNED_NODE>`
literal in run.py for a new replay, verify this path-only substitution
reverses to the normalized archived controller, use a **separate** new
input manifest (only the path-configured controller hash may differ)
and retain original manifest. Do not overwrite archived evidence.
Compiler package metadata included but no unverified global install
or fallback tool. All original source/project configuration bytes stay
unchanged.

With an authorized single serial slot, resource limits and exact frozen
inputs, use a clean directory without evidence and invoke
`python3 run.py authorized-static-ts`. Version check, graph strict
compile, graph exact emitted JS, catalog strict compile, catalog
exact emitted JS in fixed order. No JS on compiler error; no retries,
no source rewrite. New run is distinct evidence, never an attempt
to replace the old held Node stripping results.
