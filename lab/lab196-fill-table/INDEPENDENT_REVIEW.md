# Independent reviewer receipt, 2026-12-27

**PASS, bounded negative.** Independently re-executed from a fresh
isolated source directory, not from the original runner's cached outputs.
The three exact archive hashes, cohort manifest, generated cases and input
matched the original byte-for-byte; official XSH68e80 x86-64 Linux runtime
and checker hashes verified; checker clean. Unmodified donor source and
module config preserved.

- Cohort manifest SHA256 f7e668d3ac27f1c4e7ae7ceba3670d67b28a6a6615bfe7a8e49d4f2f0c5bd0f5;
  cases 6eac3b4ae1ae9a565c278755cdb1b3602954e765e7746730a6011ed95ac0c0d8;
  input c30225b9f3a3ca89e232f622c365f1f52fc061a0a1407fe2fd003dca7296e258.
- Default and forced frames independently executed and compared against
  complete independently generated table oracle. All 49,152 slots exact.
  Both outputs, both runtime-stats outputs and profile output SHA256
  a6dddd1db20f0a0fd5a2f099e681b59ace51ac3d3fd854b9a11447c755964387.
- Independent A/A execution 76,276 requests and 19,403,028 requested
  bytes in each run (60 B above original; cause not established).
  Independent tracked peak 1,720,300 B, live balance 89,848 B.
- Complete 214-site/563-edge profile, no omissions or dropped paths.
  fill_table 56,979 requests /14,063,138 B inclusive; direct of
  56,785 requests /13,615,600 B; direct word_and zero.
  Exact same residual 194 requests /447,538 B as original.
- Original archived receipt manifest preserved. Independent raw A1 SHA256
  0c64993513fe017cb54d7b58eed70929d79a3c00679f711f359187a6dab4477b;
  A2 4591aeba879fcfde050fe2eb3307727502a55e6e2f8f3dbf876ff57f02c4cef9;
  raw profile 9395d5fad0276611141f04644935988e2736d1edc8c86052a93e5dd3c66e2b21.
  These independent raw files remain isolated; the original archived data
  is sufficient for receipt validation and regenerated source inputs.

Both residual fractions remain below the preset 5% threshold. Reject
this bounded source-supported optimization lead. No whole-link, musl
fixture, native, optimizer or product-performance claim. The current
full XLD fixture materiality remains unknown.
