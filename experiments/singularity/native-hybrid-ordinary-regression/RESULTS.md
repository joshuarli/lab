# Ordinary shallow calls with stdout exactly once

Evidence-only follow-on to Lab #240/#242. These three tiny ordinary source
fixtures isolate a named caller and leaf from prior record update, default
argument and fallback controls. This is a fixed-source output oracle for
future native-to-interpreted call qualification, not a new semantic
feature, native admission, installed dispatch or performance measurement.

The frozen controller ran once with official Linux x86_64 ordinary XSH
release34d13701b43f9850420efc98e68b0f87bec74565. The original tool
checksums and preregistration are preserved. Both tools' hashes verified,
both version commands succeeded, all six checker invocations status0 and
no JSON diagnostics. Both ordinary runtime routes agree exactly on the
following complete stdout/status and stderr:

| Source | Status | stdout (LF after every line) | stderr |
| --- | ---: | --- | --- |
| success.xsh | 0 | entered / 6 | empty |
| returned-error.xsh | 0 | entered / held | empty |
| fault.xsh | 3 | entered | division-by-zero, exact span 3:3–3:9 |

Arithmetic and Result expectations are preregistered independently of the
runtime. The fault's source line and primary span match exact raw
diagnostic; neither route emits a result line or additional marker.
Runtime stdout and stderr byte-for-byte identical across both routes.
The actual fault diagnostic does not print a caller stack; retain the
observed ordinary format, not an invented traceback. The checker status
text contains timing and is not used for performance or compared.

All fourteen original commands (2 version, 6 checker, 6 execution),
controller status0, stdout and empty stderr are retained. Every raw hash
was checked against the original manifest. receipts.json contains 42 raw
command/stream entries with only exact fixture and binary directory
prefixes replaced by literal placeholders ${FIXTURE} and ${PIN};
original and normalized lengths and hashes and per-prefix substitution
counts are retained. The normalization was reversed and every original
raw byte verified before writing the archive. No other fields or language
observations changed. Controller streams and original manifest are
verbatim. See REPRODUCE.md and verify.py.

This does not qualify explicit logical stack frames across a native
boundary, resource unwind or cancellation, effects other than stdout,
recursive or generic calls, verified call-target transport, native
execution, current source compilation, or XLD/XTS performance. Those
remain separately owned qualification work.
