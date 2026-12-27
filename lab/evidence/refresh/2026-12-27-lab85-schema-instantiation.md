# LAB-85 result — actual generic schema boundary and absent concrete-cache attribution

Disposition: **hold concrete schema-cache performance changes**. Actual pinned frontend logical observation useful, but not a cache-hit/duplicate-cost signal. No C6 engine tuning, SQL/database execution, XSH/native build or production changes.

Exact prereg5f9cd8b7 and fixture commit541f43a2 before execution. Actual XSQLite53fc58e261b5eb5739cd6c0b557250f4e0ff9756 source archive, required released aefac4c66738423eabc7269fb7cf824be13aa592 xsht SHA8502c2acea8e7f5693e133e20ed5ed93f984c4c9473966bc4c968987d0d67bf9. All76 source bytes match prior verified archive manifest; private fixture sources add six exact files; before/after source manifest SHA68c1464c05b1156ffe42f23688e551928fe0532b951100ab6ab618b39ad04dfb identical. No source repin. 10 actual processes (six ordinary check, four hidden diagnostic frontend-stats), 30s guard each and no guard hit, minimum available4,711,372KiB vs1,572,864KiB. No timing claims.

## Actual workload shape

Unmodified actual XSQLite src/sql/expression.xsh, 63,081 UTF8 bytes, source SHA068025c97900c632f1e7ac15dee0db9045a0a4aa9b7af7e144ff64ec7301cee3, exported parametric schema Step[T] line14 ({pos:Int,value:T}), 42 lexical bracket argument uses (43 including declaration T) of which ast.Expr16 and ast.SelectBody3; 23 different lexical argument spellings excluding T. Exact Step constructor-name lexical sites68 (not ParamStep/etc). Actual src/sql/parser.xsh 34 expression.Step bracket uses including ast.Statement22, 13 distinct argument spellings; exact Step constructor lexical sites59. Balanced-bracket census retains exact file/line pairs, excludes generic declaration T from use count, does not prove distinct resolved Type identity, execution count, cache request cardinality or duplicate allocations. Actual src/contracts/ast.xsh's Expr, Select, Source, SelectBody and CteBody enum boundaries admit recursive typed tree shape. Do not change recursion/type acceptance just for performance.

## Actual checker controls

| Case | Result |
|---|---|
| actual expression library | rc0, no diagnostics |
| repeated equivalent Step[ast.Expr] through two aliases and two constructor calls | rc0; aliases compatible in typed consumer |
| distinct Step[ast.Expr] vs Step[ast.Select] through two aliases and two constructor calls | rc0 |
| incompatible explicit argument types, Second→First | rc2 check.type-mismatch, bad-arg.xsh:5:41–42, primary label exactly expected Step[Expr], found Step[Record] |
| separately owned shadow.Step[T] has same fields, default pos99; actual original supplies pos, separate shadow omits it | rc0 |
| omit required pos from actual expression.Step only, same sibling shadow definition exists | rc2 check.record-constructor owner-negative.xsh:4:59–84, exact missing required constructor field pos; no default from other owner |

Exact positive/negative check JSON/status (and raw stderr) archived. Import source/default identity must survive any interning or generic-instance memoization; structural field equality alone insufficient for constructor provenance. No fixture code executed.

## Actual logical frontend-stats results (pinned aef)

All four successful one-root rows (tracking active, zero diagnostics, exact source length/path) using existing hidden diagnostic command. Same-repeat logical fields and body checks exactly equal same. Measured counts are whole invocation including imported modules and extra diagnostic route, not production runtime/ordinary checker time.

| Counter | Original expr | Same Step args | Distinct Step args | Same repeat |
|---|---:|---:|---:|---:|
| actual body-check entries | 106 | 109 | 109 | 109 |
| schema_argument_visits | 42 | 46 | 46 | 46 |
| constructor_generalizations | 0 | 0 | 0 | 0 |
| constructor_template_binding_visits | 0 | 0 | 0 | 0 |
| scheme_instantiations | 625 | 625 | 625 | 625 |
| successful_generic_call_resolutions | 0 | 0 | 0 | 0 |
| generalization_type_visits | 2,092 | 2,110 | 2,173 | 2,110 |
| instantiation_type_visits | 1,802 | 1,802 | 1,802 | 1,802 |
| generalization_binding_clones | 0 | 0 | 0 | 0 |
| output_type_nodes | 15,453 | 16,585 | 16,648 | 16,585 |
| evidence_nodes | 5,127 | 5,019 | 5,019 | 5,019 |

**No actual concrete schema cache attribution.** Same vs distinct differ in 63 generalization visits and 63 final output type nodes; distinct Select/Expr shape and typed source lengths (324 vs327B controls) differ, so this does not identify hit/miss/duplicates. Schema argument visits and scheme instantiations unchanged for same/distinct; no observed work in constructor-template-generalization/binder-normalization counters. This deprioritizes that specific counted template path for this actual diagnostic sample, not proof templates are globally free. Lexical Step argument count and schema_argument_visits happen to both be42 in the actual library case; **do not equate them**. No call-count→cost or throughput extrapolation.

Source exact aef hidden frontend_stats measure_source :1043+ creates extra lexer, CST, parse/load/check, optional fallback check, compact/declaration metrics, lower probe, invocation-scoped inference counters. constraints.rs :1422 and1498 count SchemaExpectation mapping, :1480 generalize_scoped_constructor, :1465–1470 template binder normalization. None measures concrete RecordConstructors hits, mismatches, vector compare length, mutex wait or Type clone allocation. Retained semantic type metrics aggregate different structures, likewise not per-schema counts.

## Source-grounded next observer, only if LAB34 justifies

Actual constants.rs exact fc2a2df5163ab62712316d4c425e3468146ff959:
- :1785+ contains_template_parameter recursively checks Type for inference/tag/template; :1815+ instantiate checks arity and active recurrence before cache (never bypass), exact definition+argument Type equality under shared Mutex linear .iter.find, returning cloned Type hit; resolves only missed schema fields in defining namespace, bounded_type_size, successful concrete insert. :1517+ finish_constructor_inference resolves fresh argument variables before concrete instance call; :2259+ existing test ensures unresolved prototypes don't enter cache and two separately resolved equivalent arguments yield one instance. Type::clone may share composites/Arcs; don't estimate physical allocation from logical type node traversal. 
- Policy of concrete-key interning cannot discard namespace, TypeDefId, role/owner, type argument identity, alias/nominal/constructor default, recursive/expanding application rejection or unbound inference path. Same structural fields with distinct source origins demonstrably differ in allowed constructor arguments (this study).
- Separate ExpectationWalk :628–644 has per-walk map keyed TypeDefId to exact vector (arguments, argument_contexts, expectation), nonempty args only memo, known returns clone; :1559–1568 instance_expectation starts fresh walk, :1568+ resolves before provenance and active recursion guard. Even equal structural record shapes must not conflate exact schema expectation identities and contexts. RecordConstructors concrete cache and expectation walk are distinct; no combined optimization until diagnostics and measured work identify one.
- Narrow optional observer proposal after actual released LAB34 phase data: counters for instantiate requests, arity/recursion rejects, cacheable/uncacheable (explicit inference), exact hit/miss, successful new entries, candidate row inspections and definition-ID matching comparisons vs argument vector equal/mismatch, recursion depth/field expansions; separately clone calls, schema expectation walks/empty-args/known/remember exact hits and misses/context comparisons, constructor-template generalization. Source-id/type-def-id aggregation must remain in exact arena/owner; export bounded volatile counts/keys rather than private type dumps. Count clone *requests*, not physical allocation; if needed separate same-thread requested alloc/count deltas for disjoint leaf hit clone or miss's exclusive construction (avoid nested recursive double counting), validate sum/residual against existing check-phase total and disable counters for ordinary performance. Prefer instrument comparison counts without holding extra state across locks or perturbing ownership. Confirm each counter semantics on exact small before/after tests (same vs distinct and distinct owner default proof above, unresolved constructor prototype, recursive/expanding negative, qualified alias and nominal deps), then actual XSQLite expression/parser or XTS relevant real root with Full checker/declarations/bodies and ordered diagnostics. If observed concrete search/clone/expectation share is immaterial, stop; simply introducing hashed cache when Type hash/ownership/clone work dominates can regress.
- LAB34 phase-capable publication still required; no schema-cache insertion, key relaxation, new compiler build or production patch. Executable control plus exact future observation contract, not implementation readiness.

## Evidence

Fixture SHA f5cc7972cd3e6705bb077773a57546e06c0cea11bc5f6453987cc85a4e96b29a, run.py 8aeb98ece880362e2020a4705bc1258c6962610ff2e9f88f0d9402e2941b967b. Frontend summary55d1ff275457c7ddbb4265ba6c60d856c1ac99d2a2f9b3379d50e5d7b22ca584, checks f9ea0633ddcb68c51f72b33613a1615e2971a364e378aba20e78b96e092c9baa, lexical census ade33fab19abd695773987d3132711817d6a7dd9623acc9f5549b18a59afed4a. 36 lossless raw files fetched back byte-identical: check envelope ad0918aa2bb7ff59b590028fbbbbc0a223f28f00 (18), frontend72df31bee49796a5bb496fab4faaf85f8874d37b (12), summary5389dd9e97982debd255f2281f693b009a39b577 (6). Raw output includes incidental instrumentation fields, no time/RSS/performance conclusions.
