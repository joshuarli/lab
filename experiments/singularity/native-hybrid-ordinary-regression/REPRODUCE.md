# Verify or replay

Run `python3 verify.py` here for read-only archive verification. It does
not execute XSH. It checks the original frozen input/runner hashes, all
normalized raw-record hashes/lengths and original manifest correspondence,
and independently verifies all observed typed status/output/fault gates.

Optional actual replay is separate and requires an authorized isolated
ordinary environment with the exact official Linux x86_64 release
34d13701b43f9850420efc98e68b0f87bec74565, binaries named xsh/xsht in sibling
directory xsh-release34d13701-shared, verified by TOOLCHAIN.sha256. Copy
only the original frozen source/manifest/controller files into a fresh
directory (no evidence/), then run `python3 -B run.py`. No substitute
toolchain or modified source. The controller explicitly checks hashes,
resource floors and both ordinary routes, and stops on first mismatch.
No network or native execution is requested. A replay is not necessary to
validate this evidence packet.
