Exact XLD current ee6c488c48cb02a8131203f5d3ebbf7278991fbf
public production modules unchanged (cpp0d61b024, rust edcd3622,
demangle582205d0), prior owner test90b312f9, names table704623cf.
Owner test recursion_depth_is_bounded covers C++ P100 success/P5000
refusal, nested malformed2000, Rust I5000 malformed and backref;
not precise guard boundary, sibling restoration, or iterative long
qualifier list. No owner mutation/new admission/architecture.
Exact depth derivation: C++ encoding enters depth1; name restores1;
each read_type increments and restores on exit (cpp388–422);
n pointers + builtin consume n+1 entries, so max n254 under guard
depth>=256 before increment. Rust read_path enters depth1 and generic
base returns to1 (rust246–249,290–313); generic_arg read_type each
increments/restores (316–343), pointer recursion then builtin h=u8
(369–371); identical n254 cutoff. Adjacent253/254 expected exact
formatted text,255 original name fallback. Two sibling 254 branches
must each use restored depth (C++ types_until appends List[Ty] records;
Rust list appends List[Str]); second255 must refuse whole unchanged
name, not partial output. C++ 300 iterative K qualifiers use List[Str]
without cumulative recursive depth (403–416), expected all 300 const
suffixes. Disabled source direct return (demangle.shown).
13 ASCII controls, exact frozen output from manual structural
arithmetic, not actual product yet. Single ordinary official XSH
34d13701 xsh97807843b025a8194718a85f7beb5da2a6678261fa739e20995b1ab5bb6d4ad8,
cwd exact isolated source modules, XSH_PREPARED_CACHE=off, no forced
second run, no checker separate process (ordinary invocation checks).
Max 10sec/1GiB, MemAvailable >=1.5GiB, disk >=1GiB; stop first failure,
retain raw, no retry or tuning. No native/product perf, source/owner
change, no host access. This tests existing ordinary diagnostic
presentation, not general recursion safety or all demangler ABI names.
