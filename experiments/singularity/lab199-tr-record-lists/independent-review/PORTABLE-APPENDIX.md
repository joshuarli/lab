# Portable independent Stage2 audit launchers

Original reviewer manifest SHA256 42e647f80788419c371ede10ac1d765014ee39281b6fc2addf9d619ec49a4aec and review b3ef86620e51d8526e86df11582a7109d17f30a3668895c8d8186725a94f70ef are retained unchanged. The two launcher copies here accept an explicit evidence-workspace root instead of a machine-specific absolute path. `stage2_audit.py` unchanged. No predicates, inputs, comparison, candidate or raw receipts changed. All four Python read-only audits rerun and their original stdout bytes match exactly; no interpreter execution. Supply the directory containing the Stage2, Stage1, LAB198, and LAB202 evidence subdirectories as ROOT:

```sh
python3 check_smoke.py ROOT
python3 check_smoke.py ROOT ROOT/singularity-tr-stage2-private/combined-evidence/stage2.4096.default.stdout.gz
python3 check_smoke.py ROOT ROOT/singularity-tr-stage2-private/combined-evidence/stage2.16384.default.stdout.gz
python3 prior_readback.py ROOT
```

Original launcher file hashes are preserved in original manifest. This appendix supplies only location normalization, not a new qualification or replacement of original receipts.
