# LAB-203 prospective record composition and owned Buildlib receipt witness

Status: running, bounded private Lab research, no production edits or promotion.
Root reserved LAB-203 after verified current Lab master360b0527be7e525e4c0c056a8f73ea79395ca4be
complete tree (highest task LAB202) and no matching PR/issues/branches.
No public ID allocation or publication before root review; no host, real
qualification/deploy, model spend, sealed tasks, or Stage2 compiler changes.

## Question, actual anchors and scope

The owner XSH #1737 merged f996315b6cc5a551cafea10ccd9214ea07a970d7 explicitly
asks exact absence, independent row composition in a real Buildlib/IaC
revision/build/qualification workflow, and artifact-bound receipt, separate
from ordered value spread. Inspect XSH5ee713296f08f8bc52550b34e31f0804df3c2756
current roadmap/SPEC/AGENTS and actual checker expr.rs blob54fc327a42ad65ff42a94da5981f0b354f9bb087:
static structural record field rows are lower bounds; current spread records
exposed prior writers omitted from later spread type, and refuses when
unresolved. Only a leading inferred spread followed by named overrides gets
existing sealed RecordOverride semantics. Current known named overlap uses
last writer and its type. Existing QuantifiedRows.lean ecea8489... models
resolved nested field requirements/forwarding of one row, not inference
of independent row unions or absence. Update.lean 65bd43c6... models ordered
functional update and disjoint paths, not new spread inference. Existing
ArgumentOrder and LAB31 distinguish final storage mapping from evaluated
source events. LAB45 private nominal provenance warns structural conversions
are not origin authentication; LAB14/22 representation and native #1655
explicitly owner-held remain separate. LAB197/127 outcome rows are not
structural record rows. Full exact 31 donor/Lean/study blobs in source/
source-manifest.json SHA13ca6be220bf3cbe13f7a6f082428fcb2530cddd74d2ea30e235985cb55b4fe1.
Current exact excerpts/owner facts in source/anchors.json SHA
1dc1fac1cf141016451f0165277972c41d1d12415d9de911b82a7432ac0ebf6f.

Real Buildlib d2cf4d149c76bf0046e13189de9f01abce1b78b3, AGENTS/charter/roadmap/
TODO read; no overlapping open PR in connector at reservation (open #188
module-graph mirror, #167 scheduler, #113 setup), separate reserved setup/
tool-lock reliability work explicitly untouched. Real unchanged files:
- release_assets.xsh f1a28787e516a130bbb04b2047e2efc9a4027a77 lines78–103
  takes dynamic Map[Any] extra, refuses required-field overlap, then sets
  six required manifest fields; manifest_text validates and canonicalizes.
  release_assets_test.xsh d55036bce1367ab42fcc7fc3ba86b9ffc655dc4b lines98–166
  has real nested toolchain/archive, Bool, canonical mixed list+null,
  insertion-order and required-key clash witnesses. Dynamic extras stay
  dynamic: exact typed-row composition cannot replace the existing API or
  its independent value validation. Typed projection into Any is not admitted.
- stage_xsh_release.xsh 1a07c0f9e2de0497759653ac79978243a14fdde9 lines53–69
  derives actual staged-only receipt from source revision/tag/url, archive
  bytes/digest and library-lock digest; package_xsh.xsh 100b3b95... packages
  actual module bytes. package_test.xsh df18da22... lines111–184 is an actual
  private exact Git commit/dirty worktree + artifact/lock deterministic test.
  Replicate that owned fixture pattern with exact unchanged stage/package
  sources and two fixed distinct commits/artifacts. No release/gh/deploy.
- release_gate.xsh 21affdff... pure CI decision is exact-green commit/tag
  eligibility, not artifact authority. Replay its actual local decision
  separately from independent byte/receipt checker. Tool_cache.xsh e555721d...
  actual lines308,329,361,404 separately corroborate one-sided Pin spreads;
  do not change/execute tool-cache or touch claimed reliability migration.

Question: can an inferred callable over two independently inferred exact
structural rows express disjoint composition using existing `pure` and
spread expressions, retaining payload types, complete shape and reusable
forwarded constraints? Two actual varying contexts (manifest header +
heterogeneous extra shape, and stage source + artifact + qualification
shape) seed semantic witnesses. No promise syntax saves code for all fixed
shapes. Compare strongest actual explicit typed record composition and
existing one-leading inferred override, not dynamic map alone. If concrete
strong incumbent does everything simpler, report refine/reject utility;
no claim of new XSH engine support from this detached model.

## Prospective detached executable model

Frozen existing-syntax source `frozen/composition.xsh` SHA
6ebe48ac7775fa16bd7e0b499caf63402d23d6e6c2b893b87764748e60622ed3.
Parser only unannotated nonrecursive pure expression bodies, literal record,
spread, projection, calls and scalar literals; unsupported syntax refuses.
Infer fresh independent parameter variables from the parsed body: compose
and forwarding expose result Union(ρ0,ρ1), obligations Exact(ρ0), Exact(ρ1),
Disjoint(ρ0,ρ1). Source/artifact/header/qualification independently constructed
exact symbolic records with payload variables; resolve at closed typed call
instances, preserve all labels/types, no explicit row-parameter syntax.
Disjoint inferred union rejects collisions even same type; ordered concrete
literal/known overlap is separately right-wins retaining final type including
explicit null; leading unknown record override preserves hidden remainder.
Exact shape evidence only from construction/full checked value fact, never
lower-bound schema absence; width conversion narrows known fields without
stripping actual value, different branch joins lose exactness, same complete
shape can retain it. No dynamic Any field traversal, no arbitrary inference,
recursive/polymorphic unification, nominal/provenance or compiler proof.
Source/state effects and static shape separate; eval source order once and
last storage writer, checked failed operand retains trace and no result.
Python model SHA204515dced337c50a4d398b824b5f7b3aa4e051162ae100c802a765e92ba425d.
Independent oracle SHA7b5d5a0d9a8bed4a92a6366d3e7ce9421edd15da3bf4b550953e9a6a7480e1ac.

Finite independent oracle uses 3 labels and 5 states per label (absent,
Int,Str,Bool,Null), 125 exact row shapes each side, 15,625 ordered pairs.
Compose and independently inferred forward each 15,625 typed/value checks:
729 disjoint accepted, 14,896 overlap refused; 15,625 separate ordered
right-wins controls incl14,896 overlaps. Verify generated symbolic scheme
has two distinct variables and constraints survive forwarding, not fixture
label table. Independent expected value/type from declared finite atoms and
set predicates, not model's inference. 12 separate width/branch/hidden-field/
known overlap/leading/rest/type controls; four real Buildlib manifest shape
variants (+3 required-key clashes), two stage placeholder shape/observer and
two attach shapes, four independent ordered effect/failure trace controls.
Nine deliberately wrong model outputs/alternatives must each be distinguishable
(collapse two variables, right-only dropping row, erase types, first writer,
null absent, lower-bound absence, sorting evaluation, skipping overwritten
operand, publishing partial failure). These are finite wrong-model stressors,
not actual production compiler mutants. Any counterexample rejects candidate.
No timings or allocation measurement.

## Exact deployed product and actual reference witness

Buildlib bootstrap/xsh-runtime.lock exact31M raw pin 1e120b4f4ded33c6279bcdfa881cb00241e5298c.
Acquired official published tar.xz metadata and payload 22,249,040 B sha
f0e426143b5169bd3aafc01ef5c03d25f1425e0d30f20824945c922c6230e081;
extract only two regular expected members, exact xsh 31,002,344B SHA
 d1f1127e573f18a03a74adcb113183d681f888260be65e16df3b9751e38e9b65,
xsht44,259,944B SHA35bcf804651ef11dc349eb30c8fa6714114c7055e80d8184e0312b8e3ed43231.
Metadata SHA39135478f3bc0018e2fb2e310a3f362033f0cdd9a53a44741a3ea05c2a4753b9.
No substitution of newer shared4201, no current master product claim.
Run only after root explicitly grants serial resource slot. Verify version,
manifest and source before actual execution. 13 ordinary controls predeclared
8 checker-admitted,5 intended refusal (exact literal disjoint, independently
inferred two-spread, width-hidden, branch-hidden, later-spread-hidden);
checker failures never executed. Positive known overlap with both type-change
and equal-type, existing one-leading and explicit last write, actual
one-sided Pin constructor, null present, source order and first-error
control; actual default/forced frames cache-off expected exact stdout/status
and stated diagnostic/error code membership. Pinned behavior is measured,
not inferred from newer current source. Any unexpected mismatch is recorded
and holds actual qualification rather than post-hoc expected edits.

Actual unchanged release_assets with just its transitive source closure,
8 dynamic manifest rows both routes: 5 accepted including insertion order
and complete canonical bytes via independent Python canonical serializer,
3 required-field clash refused. Dynamic Map[Any] remains baseline API.
Actual changed Git fixture file content frozen in git-fixture.json, two
fixed local commit author/date/content; dirty worktree differs from either.
Check independent reconstructed Git commit-object SHA, committed module
bytes, actual stage/package executed in owned local fixture both routes
for each revision (four stage outputs); exact zip, lock, receipt, module
contents, ordered receipt and SHA256SUMS independently verified using
Python zipfile/hashlib; same-revision arms byte-identical, distinct revisions
and archive bytes. Repeat occupied-output refusal each revision and bad
revision refusal leave old bytes/no output. Fixture dummy URLs not fetched.

Actual release_gate pure local CI observer 6 scenarios each revision per
route (green exact, wrong revision, incomplete, missing, red, existing tag),
24 observations exact. This does not verify real CI or grant publication.
Independently recompute artifact identity from staged files, bind expected
commit and actual bytes against separately supplied trusted local fixture
verification result. Run actual typed row composition on these exact owned
verified values, not fabricated artifacts: stage/observer/attach shapes
and complete values, compare explicit typed named constructors and strongest
one-leading inferred incumbent (actual checker and both interpreted routes,
4 rows per admitted incumbent). One-leading checker refusal if any recorded
without substitution; explicit incumbent must pass. Report shape/authoring
utility relative to best passing incumbent but no apples-to-oranges byte
count or general superiority.

Local eligibility predicate uses actual independent observer + CI result +
receipt equality and recalculates actual archive/lock size and digest +
revision/tag/url and state. Qualification field shape alone is never
sufficient; no assertion that trusted fixture observer is cryptographically
unforgeable or authentic outside this experiment. 52 planned finite local
eligibility arms: two matched valid fixture combinations, 50 deliberate
refusals (unqualified/missing observer or CI, wrong typed tags/size, wrong
source/qualified revision, wrong digest/lock/size, same-size actual modified
bytes, other artifact/revision, wrong/red/pending/existing-tag CI, state and
release location mismatches). No actual deploy or external state change;
only pure Boolean/result observation. Actual source and receipt policy not
changed, never trust a green commit or qualifier-shaped fields alone.

## Budget, order and decision

64-path immutable INPUTS.sha256 SHA8d939a239f638b1be18570db3224a9c4a1803dd98626d7ad7dc763f58ca94bfb
includes all code, exact donor source, fixtures and pinned archive/binaries.
Controller SHA fed73f564209f20e0751ab901a5b26ca3145db10192ba11b79de766afcefc16a;
independent artifact oracle SHA6def03e2cc24da46d745b9c5e8e2b453d2c9dc8d31048cc16479717acf5512b5;
pure promotion SHA4c947d2dde8de8810d7648fe38271f6ae22311dfc7731d99f29c6a8ef03b49ab;
actual-controls index SHA845ed47f7ea5a2603ada7cb367db2de0e268039ef8fbe3a9fc0a2cad50b6a268.
Initial actual model finite run only after this freeze; small Python ≤1GiB,
30s total. Actual pinned donor gate only when root releases serial slot,
1GiB per subprocess RLIMIT_AS+available, 60s/child, ≤250MiB private disk,
local Git with no remotes/credentials and private HOME/TMPDIR. No retry if
resource unavailable or semantic assertion fails; preserve raw failure.
Any prospective test-only harness syntax correction requires root review,
append-only amendment before rerun, no expected semantics/model retuning.
All finite tests, concrete actual witnesses, negative boundaries and
independent review must pass to recommend further narrow research; any
semantic mismatch reject/refine, access or actual gate hold report explicitly.
No native lowering, general type soundness, source-performance, release,
Buildlib or XSH feature promotion. A structurally correct model is not proof
that actual product supports this new composition. No Stage2/common source
edits. Root decides subsequent publication or owner handoff separately.
