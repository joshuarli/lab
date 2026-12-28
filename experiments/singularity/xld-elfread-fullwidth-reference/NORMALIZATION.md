Only the three private command/environment path prefixes are replaced:
study directory -> @PACKET@, pinned XSH pair -> @PINNED_XSH@, local
Rust toolchain -> @LOCAL_RUST@. These aliases are logical labels, not
local paths or download instructions. No output text changes: all
18 stdout/stderr files are exact original bytes, and the original
command JSON SHA256 is preserved in the normalized JSONL. The complete
original receipt SHA256 manifest and controller logs are unchanged.
The original private path values, unnormalized command JSON files and
emitted executable bytes are intentionally absent. Artifact metadata
contains only executable hash and size. The original runner is
archived as evidence; the portable verifier neither replays execution
nor depends on installed tools or private paths.
