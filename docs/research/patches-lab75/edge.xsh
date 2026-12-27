use src.storage.codec.page
use src.contracts.failure

proc error_case(name: Str, result: Result[Bytes, failure.DbError], expected_kind: Str, expected_message: Str) {
  match result {
    Ok(_) => { assert false, name }
    Err(e) => {
      let kind = if e is failure.DbError.Range { "Range" } else if e is failure.DbError.Corrupt { "Corrupt" } else if e is failure.DbError.Misuse { "Misuse" } else if e is failure.DbError.TooBig { "TooBig" } else { "Other" }
      assert kind == expected_kind and e.message == expected_message, name
      print f"{name}: {kind}: {e.message}"
    }
  }
}

let payload = bytes.from_ints([2, 9])?
let cell = page.TableLeaf(page.TableLeafCell(rowid: 1, payload_size: 2, local_payload: payload, overflow_page: null))
let wrong = page.TableInterior(page.TableInteriorCell(left_child: 3, key: 10))
let good = page.PageContent(kind: page.LeafTable, cells: [cell], right_child: null)
let bad = page.PageContent(kind: page.LeafTable, cells: [wrong], right_child: null)
let interior = page.PageContent(kind: page.InteriorTable, cells: [cell], right_child: null)
error_case("invalid-number-first", page.encode(bad, 0, 513, 513, null), "Range", "page number must be positive")
error_case("invalid-size-first", page.encode(bad, 2, 513, 513, null), "Corrupt", "invalid page size 513")
error_case("missing-prefix-first", page.encode(bad, 1, 512, 512, null), "Corrupt", "page 1 encoding requires a 100-byte database header prefix")
error_case("missing-child-first", page.encode(interior, 2, 512, 512, null), "Misuse", "interior page requires a right child")
error_case("wrong-cell", page.encode(bad, 2, 512, 512, null), "Misuse", "cell kind does not match a leaf table page")
let many = [cell for _ in range(100)]
let too_many = page.PageContent(kind: page.LeafTable, cells: many, right_child: null)
error_case("fit", page.encode(too_many, 2, 512, 512, null), "TooBig", "cells do not fit on the page")
let later = page.PageContent(kind: page.LeafTable, cells: [@many, wrong], right_child: null)
error_case("later-cell-before-fit", page.encode(later, 2, 512, 512, null), "Misuse", "cell kind does not match a leaf table page")

let saved = good
let prefix = bytes.from_ints([i for i in range(100)])?
let saved_prefix = prefix
let packed = page.encode(good, 1, 512, 480, prefix)?
let packed2 = page.encode(good, 1, 512, 480, prefix)?
let decoded = page.decode(packed, 1, 480)?
assert packed == packed2 and packed[..100] == saved_prefix and packed[480..512] == bytes.zero(32)?
assert decoded.cells == saved.cells and good == saved and prefix == saved_prefix and payload.hex() == "0209"
print f"alias-and-reserved: {packed.hex()}"

let empty = page.PageContent(kind: page.LeafTable, cells: [], right_child: null)
let huge = page.encode(empty, 2, 65536, 65536, null)?
assert huge.len() == 65536 and huge[5..7].hex() == "0000"
assert page.decode(huge, 2, 65536)?.cells.is_empty()
print f"65536-empty: {hash.crc32(huge)}"
