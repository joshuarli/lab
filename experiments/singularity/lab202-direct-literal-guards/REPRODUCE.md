# Reproduce LAB202 exact frozen experiment

Use a fresh private scratch directory and a verified official 4201fdd5
Linux x86-64 XSH pair placed in the sibling xsh-release4201fdd5-shared/
directory (actual hashes in PREREG/run.py). Do not run any host or arbitrary
untrusted IR; source strings checked only by the model/harness, and owned
IR files checked only, never executed. One shared serial slot and 1.5GiB
minimum MemAvailable; per-child 1.5GiB RLIMIT_AS and 180s timeout.

Extract input-packet.tar.gz into the isolated experiment directory. Check
INPUTS.sha256 with sha256sum -c, compare source bytes/Git blob IDs against
frozen/combined-source-manifest.tsv and actual landed Stage1. Ensure fresh
empty evidence/ exists. Existing prior source/harness, frozen input files
and accepted raw Stage1 oracle are included by hash; no reliance on future
mutable branch or shared cache. PREREG and append-only digest erratum remain
unchanged. Candidate is only exactly three existing leading byte guards.

Run serial and stop on the first nonzero gate:

    python -u run.py semantic > evidence/semantic.log 2>&1
    python -u run.py economics > evidence/economics.log 2>&1
    python -u run.py full > evidence/full.log 2>&1
    python -u run.py interrupts > evidence/interrupts.log 2>&1

These are allocation and exact semantic observations for the bounded
common model compiler, not a timing/RSS/native/full-product performance claim.
Independent review can compare fixed expected/raw outputs and recompute the
fresh ABBA gate with the provided receipt archive without rerunning the host.
Unpack receipts.tar.gz in a different empty directory, sha256sum -c
RECEIPTS.sha256. New timing/profile statistics vary under independent replay;
compare registered conservative gates rather than claim byte-exact timing.
For source-only previous profile census (not the current ABBA), run scout.py
beside the separately archived post-LAB201 exact receipts as documented
in SCREEN.md. No endpoint aggregate or Stage1 productivity inference.
