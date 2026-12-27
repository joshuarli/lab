# Prospective wrapper-only correction before any economic execution

Frozen first checker run: all eight baseline/candidate core/lexical/prefix
checks exit 0. Probe-base fixed_compare checker exits 2 with
parse.expected-ident at anonymous record type List[{text: Str, tag: Int}].
Its exact raw checker output and semantic log are preserved in the
first-check-refusal archive. No probe runtime, economics or corpus ran.

As prospectively allowed by original prereg and independent preflight,
replace only anonymous record syntax in the test-only wrapper with
an exported named FixedProbeSpec and use lexer.FixedProbeSpec in its
driver. Apply symmetrically to two private probe copies only, no
changed candidate/measurement/oracle/controller. Before executing again
record exact changed four probe paths in input-manifest.sha256.
Original manifest remains in prereg commit and input-manifest-original.

New manifest 72db2bc75d233a80d85b9b07e22a5dd2e0c2c5bfc06f764b644eb40ae72aa7f3,
tail a9b33170faf800c5c1cb5154f8a6627048250ee94c0effafbc4db234243cf613,
driver 94b50ad754a56ab8952bbbd28f5ed95e86c0c4d5d09965951b6cf209b47dd57b.
Candidate remains bd4ed552d91eed4b369fea0c1fc1927416461f9f58d143b3ca8620efa0a9b770,
controller b3e960b789ee1b5f1e5eaf42f87566cff7cafde1d315d695b61ea40d23e1e68b.
Unchanged independent oracle a948823b119d3a591ab5bfbeb3758f551d773d7fd51ef74ee3115b86d46c797a.
No threshold/gate change, no production source change.
