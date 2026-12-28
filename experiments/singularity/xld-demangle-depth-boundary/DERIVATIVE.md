# Config-only prospective derivative; no semantic source changes

First study remains immutable: INPUTS d6d61cc4df78f19d3478d1d13e429d36073aa7ed880c107a95b74f1f5cd5368f,
RUNNER a2321101589a7298df6c86e803659a0bbcfd5268306db8f6434c7e0211b5149a,
raw RECEIPTS310e941daf70415cf57cd32aaa9ab9c67078c040161fea0829af406f9708a8e3.
Its only ordinary child returned status2, check.unknown-module, zero
stdout before any demangler case. No depth result, no retry or edit.

Exact XLD owner revision ee6c488c48cb02a8131203f5d3ebbf7278991fbf
root `xsht-config.ini` Git7c942deb08a4385fea4861dabb78acb69b861005
has `module_path = .`; copied verbatim here. Owner Makefile
c99461d81ba006c833daf4f47d6e75534c8e5f4c uses root pinned xsh/xsht
for project commands. Exact official XSH34d `src/project.rs` Git
e7ab95d6138a8cefc24f52906fd0df1fb29d0507 lines144–151,171–183:
nearest project config above entry supplies module roots; no config
means none. `src/loader.rs` Git79ef822cea6ab17afc9d5111b3086cab8fa975f6
2121–2143: search first beside importing file, then environment and
project roots. Original failure tried src/demangle/src/demangle/cpp.xsh
and rust.xsh; owner config supplies actual root and exact copied
src/demangle/{cpp,rust,demangle}.xsh. These are the entire import closure:
probe imports shared module, shared module imports cpp/rust; cpp/rust
have no imports. No rewritten imports, module environment, fixture,
oracle, command, resource cap, source or runner change.

Separate directory: original manifests are retained as audit records;
new INPUTS includes same frozen input bytes plus owner config and this
amendment. Runner unchanged and checks new exact INPUTS before invoking
official pinned ordinary xsh once. Same 13 expected outputs and same
10s/1GiB one-child guard. This is a proposed correction of missing
documented project context, not a change to admission or semantics.
No execution before independent peer review and explicit coordinator
grant. Stop on any unexpected output/status and retain raw; no further
retry/tuning, forced/native/timing or general recursion claim.
