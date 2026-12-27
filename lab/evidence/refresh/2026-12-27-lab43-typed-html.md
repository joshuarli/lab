# LAB-43 preregistration: typed records + HTML context boundaries

[Task](../../../docs/research/LAB-43-typed-html.md).
Freeze fixture sources and expected outputs before any XSH check or run.

## Question and acceptance

Can existing XSH typed expressions and records render a genuine fleet
HTML fragment with exact bytes, deterministic order, correct text and
quoted-attribute escaping, and distinct URL fragment percent encoding?
If so no new syntax is necessary for this scope. Is plain template.render
already safe/typed or does a small library mechanism need to distinguish
untrusted text, explicitly quoted attributes and URL fragment contexts?
Reject generic framework or claiming raw nominal strings are security
proofs; a direct constructor or shape conversion is not trusted provenance.
No browser, event handlers, CSS/JS, arbitrary href schemes, hydration,
DOM, arbitrary user templates, sanitization or global policy.

## Source and frozen real oracle

- Lab base `fa3a5b64c4fbbd2c96edcef7f9046744fc9bc041`.
- Current Stuff main `829171c00eb94ace606039a43bfdc207a01f64c2`.
  Existing retained source verified against current Git blobs, no source
  generation or code execution: `crates/stuff-catalog/src/ui.rs`
  `abffaf97e56f98ffeca689072acdcbe25538912e`, `.../html.rs`
  `f4bfdfca10f723f55da169cc9573eb7a283b7776`. ui.escape handles five
  HTML characters; html.find_panel emits one li per package, exact
  attribute order and escaped name/source/latest/text/fragment, optional
  source and note. Fragment encoder percent-encodes bytes outside
  ASCII alnum or -._~@/:. This is a fragment only (not a general URL).
- Existing real checked-in golden from the same current revision:
  `crates/mycrates/tests/golden/adopt-publish/expected-generation/index.html`
  `4076802fa8451d48e94d93ef27c1015dcaecd4db`, corresponding
  `catalog.json` `8cb46ffde4c0b00bf6c1276ef638c786b3d3bb2c`.
  Extract the exact eight li children between the unique search results
  ol data-packages tags, plus one output newline imposed by print.
  Data projection (name, optional source, latest) preserves catalog order.
  Oracle is exact golden bytes, not recomputed by candidate. The
  independently authored synthetic dataset has four rows with
  quote/amp/markup, UTF-8, literal percent, reserved fragment characters,
  source None/empty distinction and already-escaped-looking text.
  Its expected byte stream is produced before execution using Python
  stdlib html.escape(quote=True), urllib.parse.quote(safe="-._~@/:",
  UTF-8) and the fixed donor row shape. Synthetic data is not a claimed
  actual valid registry row. All inputs/outputs in assets/fixtures;
  no live data.
- XSH current master `75b973873fea4edfd4eb70dc80312e488b6de7d9`.
  Current registry modules blob `34880fa9c743e6df8f43de4414bee672fbee84b7`
  has template.render(Str,Any)->Result[Str], no HTML/DOM/XML module.
  Registry API docs `fc594dfbcd6346ac94ed6263556192e5346f3d62`,
  methods `d441d8256c716fdf488290441068fed948cb20c5` (same as release),
  SPEC `87451d5087f31484f99752149397312b863c1f1e`, template tests
  `6e621d6058ad6fabf18b9122d3e6efd0910ff4b3` and actual implementation
  `stdlib/template.xsh` `13825db5b6d47e0d78b8777c65d5447049cd0999`
  all same latter blobs as release. It is pure Go text/template subset:
  no host access; raw scalar_text in render_nodes; quote JSON-encodes
  text, not HTML; missing field is runtime rendering error including
  actionable line/column. Type nominal schema has identity but record
  constructor and require are both explicit ways to establish identity.
- Exact published release4201
  `4201fdd5ccafb958839a81aa25558a671ed31d9c`, x86-64 Crabc xsh SHA
  `67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d`,
  xsht SHA `07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9`.
  No build or repin.

## Independent controls, budget

Handwritten controls in assets/controls, the two data-driven renderers
share exactly one small pure typed source fragment. XSH direct record
schema and f-string rendering, explicit per-field escaping including
URL fragment percent encoding. Check cache-off using exact published
xsht, run only accepted controls in private scratch with cache off,
normal and XSH_INTERNAL_TEST_FORCE_FRAMES=1, 30s each. Expect:

1. Donor and adverse check0, render exit0 both modes, byte-identical
   stdout to the independently frozen per-input HTML oracle (stderr
   empty). No browser parse, no assertion of production producer parity
   beyond the exact row fragment. Verify optional source None versus
   empty, actual five entities, raw text vs quoted attr, percent encode
   reserved and UTF-8 bytes. Respect exact order, no double decode.
2. typed-template check0/execution exit0. Raw scalar interpolation
   expected to preserve unescaped special characters, quote expected
   JSON quotes/backslash but not HTML entities; does not confer safety.
   Runtime missing field expected exactly template:2:5 with field name.
   Unknown fixed callable in dead branch expected syntax error (parse
   before render). Do not alter raw text.template contract.
3. Category wrappers: nominal EscapedText/QuotedAttr distinct despite
   equal field shape. Correct call check0 and exact escaped output
   `<span title="&quot;&amp;">&lt;x&gt;</span>\n`. Swapped types, raw
   string and structural record expected check2. Direct nominal
   constructor intentionally containing unescaped markup, and require
   from Any record, expected to check0 and render raw markup in isolated
   output: this disproves any generic safety proof from nominal identity
   alone. Never inject this into actual HTML page or browser.
4. Missing field and bad typed record field expected check2; compare
   diagnostics vs existing template's runtime position. No model code,
   real producer or frontend execution, network/browser, child processes
   or external filesystem writes within XSH.

11 check-only controls, at most 12 runtime arms (6 accepted × two);
30s each, five CPU minutes; stop invalid fixture or scope issue and
preserve diagnostics. No unregistered repair or added tests. Only a
later proposed correction could require explicit registration. If actual
typed source renders exact oracle and adverse outputs, favor library
escaping/safe constructors over new syntax. If type boundaries cannot
express a necessary invariant, describe the missing mechanism narrowly,
do not invent a generalized framework or claim HTML/URL safety outside
these exact contexts.

## Results

Exact prereg pushed `ebb2822734484def5aea0a1cbc863845bbd56e0f` before
all XSH checking and execution. **11/11 checker expectations, 12/12
actual runtime arms exit0**, all normal/forced pairs byte-identical
(stdout/stderr; all empty stderr). No fixture repairs, no browser,
compiler build, real frontend/consumer code execution, network access
from fixture, author models or production changes.

### Actual Stuff fragment: ordinary typed code suffices

Eight original golden search-result li rows, **1789 bytes including
one print newline**, match byte-for-byte in both execution modes:
SHA-256 `8c3d3d341f41c6b5c81db6192dbaebfa75eab432894832b762e838733a34e7c7`.
Four independent adverse rows, **1069 bytes**, likewise exact in both:
`ecb57d8647889e0c14da09737bac4b51f42bc7837a14734187cbc021f02dd312`.

The actual donor index and catalog source SHA-256 are respectively
`a1340410447e4ce0fbcad1a2a8ab7b19a85cf4adf3f9fe02a18a39dd7bbfe205` and
`9035df6aed90b78574a671fd4d05af5913ec8050430a3eb36ddff84a40b95ba9`.
Input projection SHA `1c96a08c9464b106547b495bf9ee51b01ab1d15be2ac70159b47d204a7e0c536`;
adverse data SHA `396a1ac01248681b4c9101af8bf22d49e921df39b36a67b6951f66f564169529`.
The source-independent reference uses the original golden literal capture
for actual rows and Python's html.escape/urllib.parse.quote for the
separately authored adverse rows. A portable verifier reproduced all
frozen oracle bytes; the XSH candidate does not derive output from
either reference. Real source owner code was not run.

The 30-line pure row renderer takes typed record data, preserves ordering,
escapes all five HTML characters, and deliberately percent-encodes
fragment UTF-8 bytes *before* HTML attribute escaping. In this donor
quoted-attribute and text contexts use the same five character escape
policy, but their semantic contexts remain distinct from URLs. Source
null versus empty string remains distinct in note and fragment; e.g.
missing source gives #cargo/@scope/a:~._- and plain Cargo, whereas empty
source retains #cargo//empty and the Cargo · note. The already entity-like
input "&amp;" is escaped as "&amp;amp;" to preserve its literal text,
not trusted or decoded. Non-ASCII UTF-8, percent, space, markup and quotes
inside source/name and HTML delimiters match exact independent expected
bytes. This is a small actual rendered fragment, not full Stuff page,
registry validator or frontend port/performance result.

### What existing type checking guarantees (and does not)

| Case | Check status | Evidence |
| --- | ---: | --- |
| valid nominal typed wrapper call | 0 | exact escaped span |
| swapped EscapedText and QuotedAttr carrying equal record shape | 2 | two check.type-mismatch diagnostics |
| raw Str passed as EscapedText | 2 | check.type-mismatch |
| ordinary same-shape record passed as EscapedText | 2 | check.type-mismatch |
| direct EscapedText constructor containing raw markup | 0 | exact inert output includes raw markup |
| Any record explicitly require(EscapedText) containing raw markup | 0 | same raw output |
| unknown field of typed record | 2 | check.unknown-field, named missing field |
| typed constructor given Int instead of Str | 2 | check.type-mismatch |

The valid category control's stdout is
`<span title="&quot;&amp;">&lt;x&gt;</span>\n` (SHA
`9d05130794b4914492b66ad0c8be588f0e1046f0bcf40e8fb1f943024a265df8`).
Both forged provenance controls print
`<span title="&quot;&amp;"><x></span>\n` (SHA
`70ea9e741271a301c4fc377ed7ca12c2ebf69463cdaa9a6243e4b69527805dba`).
These are correct nominal-type semantics, not a language defect or
demonstrated exploit: the explicit constructor and shape-only require
convey nominal identity without proving the escaped-content property.
No output was inserted into a page or interpreted by a browser.

### Existing template.render is a text renderer, not HTML proof

The actual typed Model input is accepted at the Any API boundary.
Template render itself accepts checked source syntax and locates runtime
errors; ordinary dynamic fields are not statically verified despite
the typed input. The exact bytes (both routes) from the tiny
template control show unescaped "<x>" and double quotes in text and
the quoted attribute; using quote still introduces JSON backslash
escaping, which does not become HTML escaping. The two independent
failures report:

    template:2:5: missing field `missing`
    template:1:15: unknown function `unknown`

See exact raw output. Syntax check of an unreachable
template branch still fails at parse time as designed, while missing
typed record fields are caught by the XSH checker in the ordinary
expression form. The template output SHA-256 is
`d5dca0d624dd13b7eba95a76f02c5848974ede758f779ddaaea4cfac3e2b8c0d`.
Do not change the generic template's existing raw text contract or call
this a regression.

## Decision

Existing typed records and pure XSH rendering functions suffice for the
measured actual fragment. **No grammar/language extension or frontend
framework is justified by these experiments.** For repeat callers,
library-level narrowly contextual serialization is the first opportunity:
take ordinary raw values, handle text and quoted attributes explicitly,
apply domain-specific fragment encoding before attribute serialization,
and keep static markup separate. Escape at the rendering boundary rather
than trust nominal wrapper names or Any/require conversion. Distinct
nominal argument categories can catch accidental static mistakes but not
establish safety as long as a caller can construct/require the raw
record; an opaque/validated escape provenance contract would need a
separate actual module-boundary qualification before promising it, so
do not invent one here. Prefer the simple existing typed input and
escaping functions when they already work.

Scope limits: exact HTML text and double-quoted attribute entities,
relative fragment policy and deterministic ordering only. No tag or
attribute name injection, NUL/control normalization, event attributes,
CSS, JavaScript, raw trusted HTML, arbitrary URL scheme validation,
browser parsing, DOM, accessibility, dynamic rendering, load,
performance, frontend author throughput or general sanitization
qualification. No production integration proposal based solely on these
small controls.

## Evidence and reproduction

[Assets](assets/lab43-typed-html/) freeze all 11 checker fixtures, two
inputs and both output oracles, statuses, exact diagnostic stdout,
all runtime stdout/stderr, and raw checksum ledger (checker timing
stderr hashes only; no timing claim). The prereg manifest remains valid.
Final archive SHA256SUMS digest
`1385246f019b7bf05a50564d994b1676f8e571944d3d75f3eb015fc6b7af5efa`
(59 entries), verified. The included verify-oracles.py reproduces
the prereg donor extraction and independently calculated adverse oracle
using the exact frozen donor directory, not XSH or real product code.

To reproduce: verify both XSH binary digests, then copy exact controls
to private scratch, verify PREREG-SHA256SUMS, use
`XSH_PREPARED_CACHE=off xsht check --format json FILE` with each source
(30s maximum). For the six accepted synthetic/data-driven controls only,
`XSH_PREPARED_CACHE=off xsh FILE`, normal and forced frames using
XSH_INTERNAL_TEST_FORCE_FRAMES=1, private module path/cwd. Compare actual
outputs byte-for-byte with fixtures and raw receipts. No real code,
HTML or author program execution.
