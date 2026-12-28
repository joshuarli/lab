Original and corrected input/source/receipt manifests are verbatim.
For each original or corrected receipt (controller exit/stdout/stderr,
ordinary command JSON/stdout/stderr), only exact private path prefix
strings are replaced, including nested module-search and controller
diagnostic occurrences. Logical aliases @ORIGINAL@ / @CORRECTED@ denote
the corresponding study directories; @PINNED_XSH@ denotes the official
ordinary release directory. These aliases do not designate actual
paths or provide access. Nothing else changes, including whitespace,
JSON escaping and line endings. The [mapping](NORMALIZATION.json)
records each original byte count and SHA256, replacement counts,
normalized byte count and SHA256. Replacement is reversible given the
original prefix values (retained privately, intentionally not disclosed
here); normalized data alone is not a claim to reproduce private paths.
Files with no replacements are exact original raw bytes, including
the entire corrected stdout. Original command JSON digests remain
in the original manifests; normalized command JSON retains explicit
command, environment, status and original stream digests. No executable,
private path values or original unnormalized private diagnostic strings.
The archived controller would execute the subject; the separate
read-only verifier does not.
