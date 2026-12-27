# XSH-717: dense scalar lists as tagged prepared-image values

Recorded 2026-12-27. XSH PR #1741 merged at master `ad9f3655c` (CI 14 checks
green: Lint, Linux builds, Lean formal build, native and rust test shards).
Branch `perf/dense-list-image-values` `3484bf323` (rebased on `7d9805049`).

## What landed

`FullValueTag::DenseList = 20` value row with a `DenseListPayload`: kind word
(0 `Ints`, 1 `OptInts`), element width in bytes (8), element count, elements
(two words per `i64`); an optional list adds the presence-bitmap word count
and words. `FullCodec::decode`/`verify` and the structural pass
(`verify_dense_value`, which runs on trusted hits too) refuse a width other
than 8 bytes, a kind other than 0/1, or a bitmap that is not `ceil(n/64)`
words. Prepared-constant codec (`ImageCodec for LoweredValue`) tags 15
(`Ints`) and 16 (`OptInts`) carry the same checks on decode.
`lowered_constant_list` (used by `lower_prepared_literal`) builds a `List`
constant literal of 16 or more `Int`/`Int?` values dense; other lists stay
shared. Images written before the change still decode through the plain
`List` alias. `verify_prepared_value_evidence` accepts a dense list against
`List[T]`. Formal: `formal/Xsh/IR/Raw/Schema.lean` regenerated (`DenseList`
row) and `formal/coverage.json` `ir.values` row added with the alias row
removed; `formal/scripts/check-inventory.xsh` ok. XSH-717 closed in `TODO.md`;
roadmap paragraph added.

## Measurements

`dense_constant_image_values_decode_into_the_dense_buffer` (debug lib test,
counting allocator, 20,000 cells; XSH `3484bf323`):

| constant | image bytes dense / plain | decode allocation dense / plain |
| --- | ---: | ---: |
| 20,000 `Int` | 160,009 / 180,005 (−11.1%) | 160,040 / 720,040 (4.5× less) |
| 500 × 40 `Int?`, one third null | 170,505 / 129,169 (+32.0%) | 212,040 / 678,472 (3.2× less) |

The `Int?` row image grows because a plain list spends one byte on a null
where the dense row stores an 8-byte slot plus a bitmap. The reviewer (XSH
captain) decided to keep the tagged encoding for `OptInts` as well: the image
is a write-once prepared-cache artifact, while warm-hit decode allocation and
retained list memory (8.125 B per cell against 32 B per `LoweredValue`) are
the figures that matter. A warm hit of the prepared cache
(`XSH_PREPARED_CACHE_RECEIPT`, small script with `const FIXED: List[Int]` and
`const MAYBE: List[Int?]`) decodes the tagged image in 0.47 ms; the entry
went cold miss → stored → warm hit → proof promoted, with `const MAYBE`
round-tripping value-equal.

## Tests

Rust: `dense_lists_encode_as_tagged_dense_image_values`,
`dense_image_values_refuse_a_foreign_width`,
`dense_image_values_refuse_a_short_presence_bitmap`,
`dense_list_constants_round_trip_through_the_prepared_constant_codec`,
`dense_list_constants_refuse_a_foreign_width_or_short_presence_words`,
`dense_value_rows_relate_their_presence_words_to_the_element_count`,
`a_constant_list_is_dense_at_the_threshold_regardless_of_length`,
`prepared_literal_list_constants_are_dense_at_the_threshold`,
`dense_constant_image_values_decode_into_the_dense_buffer`; native
`tests/xsh/dense-list-values.xsh::test_dense_list_prepared_cache_round_trip`
extended with `const MAYBE: List[Int?]`. Local `cargo test -p xsh --lib`
3765 passed / 0 failed / 15 ignored; `xsht check --summary .` 2425 files
clean; `xsht test tests/xsh/dense-list-values.xsh` 6 passed.
