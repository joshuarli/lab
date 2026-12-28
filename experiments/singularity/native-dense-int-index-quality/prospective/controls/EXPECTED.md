Frozen source-level oracle, NOT actual checked/compiled outputs.
- index-success.xsh no args: stdout 11 33 91 7 + LF.
- index-fault.xsh (-1,3,-9223372036854775808,9223372036854775807) with
  "full", and 0 with "empty": each ordinary bounds fault at line2
  values[index], stdout empty. Need freeze actual exact diagnostics.
- index-order.xsh base: outer values[9] faults first, line2, never n/0;
  index: divide-by-zero at line5 n/0, stdout empty. Assert exact actual
  full ordinary diagnostic bytes before use. This exercises nested
  admitted place read; if translator does not admit unchanged, hold
  native-specific control instead of modifying source/gate.
- index-shortcircuit.xsh: false true true false + LF (no out of range).
Each source checker first; actual normal/forced and exact current native
entry witness required where admitted; no test run or correction yet.
