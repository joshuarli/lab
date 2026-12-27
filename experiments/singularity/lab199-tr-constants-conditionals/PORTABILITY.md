# Controller portability

The actual qualified source controller is preserved as `run_stage3-original.py`
with the hash recorded in `CONTROLLER.sha256` under its original name.
`run_stage3.py` changes only the relative location of the Stage2 archived
family-census baseline to use optional environment `STAGE3_STAGE2` like the
other receipt readers. No workload, source, oracle, comparison, type or
budget logic changed. The original actual raw census and full outputs are
unchanged. Source materialization and archived receipt audits do not execute
XSH or alter the qualified common source.
