# Reproduction and provenance

This directory is a cumulative endpoint receipt, not a new optimizer
or research-task ID. Both controllers and preregistrations were frozen
before their respective execution. Independent read-only review confirmed
exact remote source Git IDs, input manifests, 32 direct endpoint and
24 separate timing observations and all metric/noise denominators.

Verify receipts.sha256 then extract receipts.tar.gz into a fresh
directory. BUNDLE.sha256 inside the archive is byte-identical to the
adjacent manifest. From extracted directory run sha256sum -c BUNDLE.sha256.
271 archived evidence/source files plus manifest; no executable binaries
redistributed. Ordinary official Linux musl release at 4201fdd5 must
match both pinned SHA256 values in RESULTS.md. Check source Git blobs
against two anchored Lab commits; extracted endpoint A-source-blobs.tsv
and B-source-blobs.tsv contain all 15 paths/IDs each. Private measure/fuel
harnesses byte-identical in A/B.

Archive retains separate packets in their relative directory names to
keep exact preregistered controllers readable. INPUTS.sha256 and
B-FROZEN.sha256 in allocation packet cover unchanged actual source,
fixture and controller bytes. Timing INPUTS.sha256 covers exact
prospective controller and prereg. Both RECEIPTS.sha256 files are
original pre-normalization provenance manifests, not the manifest
of rewritten command metadata. Only command receipt JSON absolute
path strings replaced by $ENDPOINT, $TIMING or $PINNED_BIN. Raw output,
errors, stats JSON, OS counters, summary, and every source/fixture
byte unchanged and retain original hashes. Use BUNDLE.sha256 to verify
the **published** exact receipts. Original prereg controllers and
predecessor provenance checks retained unmodified; do not edit these
records to pretend a new run matches historical digests.

For a fresh independent repeat, work in a new empty private directory
with distinct copy of frozen sources/fixtures, check source/input
manifests, use both verified binaries, preserve recorded semantic/scope
split and prospectively register new receipt directory. Controllers give
exact command order, env, resource caps, evidence form and raw metric
derivations. Adapt only output paths and predecessor receipt verification
to new copy, recording exact adaptation and new digest before run.
Keep same resource guards and no concurrent heavy trial. First controller
runs four checker calls, 16 semantic observations and 12 matched default
whole stats; second runs 24 fresh compile/whole matched default stats
with OS wait4 CPU/RSS and host snapshots. Timing controller verifies
predecessor evidence and cannot be dropped into normalized archive
and run unchanged: verify published manifest then bind fresh run to
new exact predecessor receipt manifest, preserving original controller
and evidence. No archive overwrite or relaxed noisy outcome gate.

No install, host modification, native build, release or deploy
necessary. No elapsed/CPU timing from allocation-only packet used.
Timing limited to later instrumented shared-cloud measurement. Process
RSS and tracked workload peak are distinct. Clean-host/uninstrumented
timing or prepared execution-only trial would be separate work.
