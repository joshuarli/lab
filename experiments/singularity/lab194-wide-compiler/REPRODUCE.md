# Reproduce LAB194 bounded wide helper qualification

Use exact Git objects `fb65d094b9a00424f1a275cb70694b2240190518` (post186 source anchor) and `286e827887caceb6312b3ea5a2af7a3fd6b178f5` (landed LAB190 lexer), and official verified 4201fdd5 Crabc Linux x86-64 pinned XSH binaries; the generator verifies raw binary digests. No production build/host mutations. Use a fresh private directory and serialize heavy runs.

```
python3 prepare.py /path/lab /new/private/work /path/pinned/bin
cd /new/private/work
python3 baseline_probe.py           # unchanged post186 actual baseline
python3 check_additional_refs.py    # production controls incl first frozen duplicate-hole uncertainty
python3 run_historical.py          # intermediate source exact old gate; writes baseline receipts
python3 run_family.py              # first full 38 gate + prior census stops on preserved 11 no-schema residuals
python3 run_family_remainder.py    # explicitly scoped residual holds + remaining feature/controls, both budgets/routes
python3 audit_actual.py            # independent typed/slot/init audit on actual emitted Programs
python3 run_final_historical.py    # final explicit fuel source, exact prior Programs and explicit default parity
python3 run_combined_family.py     # exact landed LAB190 lexer + exact LAB194 source, raw byte comparison
python3 audit_combined.py          # independent actual combined Program/CFG audit, exact same counts
python3 run_combined_historical.py # final combined original cases and explicit-default parity
```

`run_family.py` first pass stopping at the preserved 11 standalone no-schema refusals is a recorded scope finding, not a passing gate; proceed only if actual 38 full-family normal/forced fixed-bound results match and the exact old census residual names/reasons agree with the archived manifest. Never reinterpret old holds as success. `run_family_remainder.py` checks remaining typed source gates. The original prospective additional-controls manifest classified duplicate-hole as uncertain, pinned checker actual two-route refusal preserved; only the derived final manifest switches to check-only refusal, so no malformed source is executed.

`receipts-historical.tar.gz`, `receipts-family.tar.gz`, and `receipts-misc.tar.gz` contain raw evidence and path-normalized private command/diagnostic logs, no changed Programs, result/fuel bytes, oracle output or measured facts. The independent reviewer packet is stored in `independent-review/packet.tar.gz` with its exact original manifest and visible report; extract into a fresh directory and run the independently provided checks, not against partially extracted files. All scripts run on owned finite inputs, no model provider, sealed corpus, production checkout mutations, release or native build.
