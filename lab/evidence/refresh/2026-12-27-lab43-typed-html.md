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
