# Reproduce the LAB-190 single-factor trial

The prospective registration is `PREREG-POST186.md` on exact prior checkpoint
`c7a2eac0210d79e6635b188b8fb01cf4caed0987`. Its baseline is the exact integrated
LAB186 treatment from `fb65d094b9a00424f1a275cb70694b2240190518`. Use existing
[LAB186 prepare/replay instructions](../lab186-token-reuse/REPRODUCE.md) to
materialize that study's exact module closure, frozen inputs and official
4201 xsh/xsht pair in a private directory. The integrated source bytes match
its candidate copy and the exact archive; verify hashes against prospective
registration. No need to reexecute LAB186. Archive receipt must match
`8ef0cd730760829f0b261363380ff0d324f3ab4524ea7e4d8f093a1dbb850aba`.

The trial script's layout is `WORK/../xsh-release4201fdd5-shared/{xsh,xsht}`,
`WORK/../singularity186-private/handoff/receipts.tar.gz`,
`WORK/{baseline,candidate,frozen,evidence,test-only-baseline,test-only-candidate}`.
Create these **new isolated experiment paths**, not an existing working tree.
Copy the LAB186 candidate module copies into both baseline and candidate;
copy all exact frozen LAB186 case chunks into frozen and its
`frozen-inputs.tsv` into evidence. Copy this experiment's `lex_compare.xsh`,
`quote_compare.xsh` to both arms, its finite/lexical inputs and model into
frozen, and `run.py` into WORK. Apply the frozen candidate patch to
candidate only (the patch path prefix strips four components to lexer.xsh).
Copy the candidate and baseline lexer/numeric/quote_compare into matching
test-only directories; add this doc comment and export in the test-only
copies only:
```
## Test-only view of the original private predicate; not a production API.
export pure quote_at(source: Str, at: Int) -> Bool {
```
Verify test-only hashes in the registration. Ordinary compiler module copies
keep the helper private. No malformed source or IR execution, no production
runtime, no paid model/training sample or new dependency.

From WORK, run `python3 run.py semantic`, then `python3 run.py economics`,
then only if successful `python3 run.py full` and
`python3 run.py interrupts`. All work is serial, 1.5 GiB per-process virtual
memory ceiling and actual available memory guard, timeout180 s. Preserve raw
receipts and stop on a failing gate; no repeated speculative runs. Timing
and per-thread allocation profile metadata are archived as observation,
not a qualified CPU/wall/native/RSS result.
