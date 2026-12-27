# Independent first-authored cost screen

Disposition: HOLD at preregistered authored-cost gate. Reviewed the
frozen preregistration checksum manifest
65d66e66f8f2054459d271c9a8b6a75e50d6b646d552605a27944633deeb2a95
(PREREG.md actual SHA
86e0ba7faeea105590d6318e23d1751b3b1378d1b692d45cc97d44e0d1ae07f7).
All input/pin and CANDIDATE-HELD manifest entries verified; held manifest
SHA b53bad765081304157c5f198648f2265713c9c58f6f7976d8241daa937d5116b.

Independently inspected Git tree at current
9c93f32e875244aad954e7f51ed469bfa33a263b and actual pin
4201fdd5ccafb958839a81aa25558a671ed31d9c: both exact public
core/lib/system_report.xsh blob 2f20e3843f811b5c0d1a2a7078e3f670fcde786c,
local exact SHA6bb8f3339e8855392dc77778d7b98793112bfb3f419a4f34949bbaef9b700414.
Read exact six inclusive original source slices, checked independent lengths,
named declaration starts and SHA256. Bytes 694,701,190,197,262,269 total2313;
join with five LF separators reproduces exact 2318-byte expected file SHA
ccbb729f1cc7fb81f2bb63d18d14852df828cc80c7a22f7c833a445f81f62f2b.
No original code/expected/source was supplied to an executing generator:
no generator ran.

First authored candidate only two actual regular files:
generator.xsh 1522 bytes SHA
f5713a6b5742937394810c6de7c148250c663c283d57e0f00acfce6b74760a30,
GUIDE.md 395 bytes SHA
c8585e7874bc7514f89d2800a825e4325240b418707abc774435ea7ff4f4f2dc.
Combined1917 > floor(0.8*2313)=1850 by67 bytes; reduction17.120622568093385%.
The guide references an unimplemented prospective driver. Any additional
required authored burden can only increase cost, not rescue threshold.
Static source inspection found three pair descriptors, five ordered mapper
groups and shared emit loop, no complete named wrapper body literal or
expected-body/source import/file/argument read hooks. This is a static
source observation, not a behavioral or adversarial proof.

No XSH/checker/actual generator runtime, mutation oracle execution or output
comparison/reconstructed module checker attempted. No tuning, trimming,
guide removal, alternative candidate or source/product changes. Not a lower
bound or general proof against ordinary source generation, no semantic
equivalence or new language primitive conclusion.
