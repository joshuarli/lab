# Demangler recursion-boundary reference (ordinary only)

The existing unchanged XLD demangler test covers coarse recursion and
malformed-input limits, substitution blowup, >1,000 damaged inputs and
a donor-derived name table. It does not fix the exact adjacent
ordinary depth boundary or sibling state restoration. This checkpoint
adds a bounded ordinary source reference, not code in XLD or XSH.

Exact XLD `ee6c488c48cb02a8131203f5d3ebbf7278991fbf`, production
modules `src/demangle/cpp.xsh` Git0d61b024b3045d4caa465647ff95e3d776224470,
`rust.xsh` edcd3622d47f65a943c3fb35dc119a027f3c6912,
`demangle.xsh` 582205d0fa35f9872f9de7a916e01760e9f92160,
prior tests90b312f91ecbd46ce44915894b1055273b312039 and names table
704623cfdc2ccbe28b6f291ec8bb0ce8a09f0ee5 retained verbatim.
Official ordinary XSH34d13701b43f9850420efc98e68b0f87bec74565 binary
SHA256 97807843b025a8194718a85f7beb5da2a6678261fa739e20995b1ab5bb6d4ad8.

## Two attempts, first failure retained

[Original preregistration](PREREG.md) frozen before execution:
13 ASCII exact expected output lines. Both parsers enter at logical
depth1 and each nested pointer plus builtin adds one, with guard
rejecting increment from >=256; therefore 254 pointer wrappers max.
Source oracle separately covers two siblings at the boundary, a
second over-limit sibling, iterative C++ qualifier accumulation,
and explicitly disabled demangling.

The [original attempt](original/evidence/ordinary.json) ran one 10s,
1GiB-capped ordinary child; rc2, no stdout, module-resolution checker
failure before any semantic case. Original receipt manifest SHA
310e941daf70415cf57cd32aaa9ab9c67078c040161fea0829af406f9708a8e3.
Do not interpret this first result as a recursion failure.

The [separate config-only derivative](DERIVATIVE.md) added the exact
owner root xsht-config.ini Git7c942deb08a4385fea4861dabb78acb69b861005,
with module_path = .; official loader source confirms that nearest
project config supplies roots after file-relative lookup.
The three production modules are the full unchanged import closure.
Original probe, expected output, source files and runner are exact
unchanged. Only one new ordinary child was authorized; it returned
rc0 empty stderr, stdout exactly the frozen 13 lines (12,275 bytes),
SHA df0ca84d44864316e5726e06c33ded36534d6614f42d55f3a139cbb2476cd25a.
Corrected receipt manifest SHA
9239b2c862bf55dce3d4e63d92836793aab6002a11f7dccc50710acfb661608b.

- C++ and Rust 253/254 pointer wrappers render expected full strings;
  255 falls back to entire unchanged input.
- Both sibling 254/254 render full strings, while 254/255 falls back
  to entire input (no partial rendering).
- C++ 300 iterative qualifiers render 1,806 bytes; no implication that
  every long input is safe or accepted.
- Both disabled dispatch controls return exact original input.

Independent reviewer rederived all 13 mathematical inputs and outputs,
checked config/source provenance and exact raw process outcomes.
[Portable verifier](verify.py) independently reconstructs the expected
wires, checks both exact normalized command outcomes and hash mappings,
and does not invoke the subject. [Normalization](NORMALIZATION.md)
explains path-only aliases and retained original raw hashes.

No forced-frame run, native dispatch, generalized recursion proof,
whole demangler/ABI coverage, native admission or performance claim.
No production source mutation, test policy change or new architecture.
