# Two Buildlib diagnostic repairs

## Reproduction

Both defects reproduce in the [Buildlib source](https://github.com/laputa-systems/buildlib/tree/a8dee71a38360e7cddea279087b05653615a4d54/src/buildlib/xsh)
at `a8dee71a38360e7cddea279087b05653615a4d54`. Its target and lock
Python references are byte-identical at the [lab's Python revision](../../xsh/buildlib_reference.py).
Use the pinned Python 3.15 reference even if the fleet drops its copy.

With Buildlib's Linux arm64 XSH/XSHT release
`88bad0d59cdda37b04ee8ba4f6c0cccbb165cc59`, all 12 original
target and lock text tests passed. The target helper left raw bell
and escape characters in names. The budget reader pointed one line
too late for a list containing an unfinished exponent before a newline.
Both renderings can be reproduced with the [offline caller setup](2026-12-22-fleet-tests.md#caller-checks)
and the two modules, their tests and `xsht-config.ini`.

```sh
xsht test -j 1 ./targets_test.xsh ./lock_text_test.xsh
```

```xsh
use targets
use lock_text

print (json.encode(targets.quoted("\u{7}"))?)
match lock_text.decode_json(p"budgets.json", "[0e\n]") {
  Err(failure) => print $failure.message
  Ok(_) => exit 1
}
```

For the complete grading controls, select the [binding pair](2026-12-22-binding.md)
and [guest prerequisites](../../README.md#manual-guest-queue).

```sh
.work/venv-task/bin/python -m pytest -q lab/test_xsh_history.py lab/test_autonomy.py -k 'quoted or lock_numbers'
```

## Scope fixed before inference

Each guest gets a full editable module, its import when required and a
complete read-only caller in the prompt. Only the edited module comes
back. The judge supplies its own original callers and imports, runs the
12 tests, then compares every case to Python. A case can have several
observations. A delivery requires all of them.

| Development ticket | Editable module | Caller in prompt | Original passes | Control passes |
| --- | --- | --- | ---: | ---: |
| 26 · `quoted` | targets.xsh | lock_text.xsh | 197/267 | 267/267 |
| 27 · `lock_numbers` | lock_text.xsh | locks.xsh | 35/69 | 69/69 |

[Quoting](../../xsh/quoted_driver.xsh) covers every Latin-1 scalar,
mixed strings, printable Unicode and both quote styles. Compare directly
with Python `repr`, with a two-element list and with the real unsupported
target exception. Missing soft hyphen escaping alone breaks three cases.
Broader Unicode parity remains open. For example the original also emits
U+200B and U+2028 literally. The release regex engine rejected Unicode
character classes. Do not claim all of Python's character categories.

[Numeric errors](../../xsh/lock_numbers_driver.xsh) include leading
zeroes, missing digits, unfinished exponents, non-ASCII text, newlines
and separate unrelated syntax errors. Check direct decoding and
`locks.load_budgets` against the original Python reader. Require the
specific error types, file name, reason, full message and unchanged
input. Changing only the top-level diagnostic still misses 15 locations.

Two scripted guests made the example substitutions. Both programs
checked and both failed their judges, yielding zero proposals. No model
was used. No hidden cases or reference code go to the author.

## Pinned inputs

Use the original check prompt without extra guidance. SHA-256 values
include the module copy command in the FX prompt. The input digest
covers the judge's `input.json`.

| Task | Prompt bytes | Prompt | Input |
| --- | ---: | --- | --- |
| quoted | 20,455 | `55465602f59cc24348612e2e4a061d372bb93d259f287cecef90f933e340fa8e` | `43fb424b0e04f6c8ddb44a0e250fdd47819f240d6e1bae7bb5e94e1eb6f1f793` |
| lock_numbers | 39,406 | `336cf6c24e280543532ec574970a2254f447227b63d71aa1aca4f4045ee4d8f5` | `eb86f1b9a0b6ad298f6e764ae74360870fa19402b072d8217f8d3027ec8e1c26` |

Recheck every passing edit against Buildlib's own release and review the
patch. The two tickets share a dependency. Verify the combined tree
before proposing that both changes ship together.

## From a verified edit to a fleet fix

In the [reverse four-lane trial](2026-12-22-lanes.md), the second
observed edit on `quoted` passed after 130.14 s. The guest submitted it
after 135.13 s. Replay the [original proposal](2026-12-22-proposals/parents/quoted.patch)
and the [timed-out numeric snapshot](2026-12-22-proposals/parents/lock_numbers-timeout.patch)
against the original parents with the [manual queue prerequisites](../../README.md#manual-guest-queue).
The tests check the exact source hashes after applying each diff.

```sh
.work/venv-task/bin/python -m pytest -q lab/test_xsh_operations.py \
  -k 'int4_module_proposal and (quoted or lock_numbers)'
```

Both replay tests passed. They keep the extra inputs out of prompts
and initial grades. Each diagnostic has independent observations from
the helper and callers. One input still counts as one comparison.

The quoting proposal matched 267 frozen and 1,024 additional Python
comparisons. It manually decoded UTF-8 bytes, indexed individual
characters and grew one string. [Buildlib #149](https://github.com/laputa-systems/buildlib/pull/149)
uses character iteration, `ord()` and a single join. The new tests
failed in both original files on Buildlib `93ea1d6a5ee610aa62fca07248cabe176c433766`.
The raw proposal and revision `27ed81ce19c2c08805c3443480d7ec771dc21159`
each passed all 89 tests in the seven affected suites with the same
release as above. The revision matched the same 1,291 comparisons.
The three changed files retained the same 14 lint warnings. The PR
includes the independent Linux reproduction.

```sh
xsht test -j 1 ./python_json_test.xsh ./release_assets_test.xsh ./tool_lock_test.xsh \
  ./lock_text_test.xsh ./locks_test.xsh ./targets_test.xsh ./tool_cache_test.xsh
```

## Why a passing snapshot is insufficient

The third lock edit first passed all 69 frozen checks at 224.965 s.
The deadline was 225 s and no proposal arrived. Of 767 additional
malformed inputs, it missed 18. For example, in `{"💡":\n0e-}`
the incomplete exponent is inside an object. At line 2 column 2 the
model returned `Extra data`. Python expects `Expecting ',' delimiter`.
The patch indexes characters up to a byte offset. On this input its
depth counter reads the closing brace too. The release regression
also rejected this edit with exactly that discrepancy, with 30 other
tests passing. Keep the snapshot as a negative control. It earns no
delivery.

## Printable symbols

The [serial submission](2026-12-22-proposals/parents/quoted-serial.patch)
passed the same 267 and 1,024 cases and all 89 release tests. Inspecting
the patch showed that it only used the first two bytes to reconstruct
a multi-byte character. Of 15 further printable-symbol cases, 11 failed.
For example, it escaped both a bullet and an em dash as `\x80`. The
original four-lane solution and #149 passed all 15. Reproduce all three
archived model outcomes with the replay command above. Preserve the
frozen grade and reject the serial proposal at integration.

## Numeric follow-up

One further INT4 guest on `lock_numbers` used `--tools discover --aid none`
on the paired track. FX exited 1 after 12 calls and four edits. The
last edit failed XSHT on an ignored string. No submission. The queue
took 111.91 s with 3,993 output tokens including 1,991 reasoning.

[Buildlib #152](https://github.com/laputa-systems/buildlib/pull/152)
is a separate handwritten repair. It distinguishes top-level trailing
data from a missing delimiter inside a collection and includes line
breaks when locating incomplete exponents. On the original revision
both the decoder and typed budget caller tests failed. The revision
`c64b617470b53231846b8a66fa3a466280b3c0ff` passed the 69 frozen and
767 additional CPython 3.15.2 comparisons. All 89 release tests passed
alone and again together with #149 and a mixed quoting caller check.
Seven modules checked. Lint still exits 1 with unchanged warnings.
