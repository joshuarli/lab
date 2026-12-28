The normalized JSONL preserves every child command, environment entry,
status and complete UTF-8 stdout/stderr. Only the three private path
prefixes are replaced: study directory -> @PACKET@, pinned XSH release
directory -> @PINNED_XSH@, local Rust toolchain directory -> @LOCAL_RUST@.
System /usr/bin:/bin remains unchanged. Original stdout/stderr and raw
JSON SHA256 are retained for each receipt, plus normalized stdout/stderr
SHA256. The original receipt manifest is preserved verbatim with
relative paths, including the hash of the excluded local executable.
Private prefix values and binary bytes are intentionally absent.
The normalized receipt verifier independently checks all metadata and
wire values, not byte-for-byte reproduction of private path strings.
Controller logs are exact unmodified. Prospective source manifests
reference six original public source blobs, of which three XLD kernel
files are included verbatim; three XSH snapshots are identified by full
Git blob IDs rather than duplicated. Historical private patch identity
was checked before the run but the patch/manifest contents are not
included, and no candidate execution occurred. The original runner
is archived unchanged to record the exact procedure; it references the
private source snapshots/candidate manifest and is not a standalone
reproduction instruction. No replay is needed for metadata verification.
