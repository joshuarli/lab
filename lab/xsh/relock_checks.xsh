use tool_cache
use tool_lock

const TARGET = "aarch64-apple-darwin"
const SHA = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"

pure entry(tool: Str, size = 3, digest = SHA) -> tool_lock.LockedEntry {
  let pin = tool_lock.Pin(name: f"{tool}-{TARGET}.tar.xz", size:, sha256: digest)
  tool_lock.LockedEntry(repository: f"laputa-systems/{tool}", product: tool, tag: "new", version: "",
                        assets: {[TARGET]: pin})
}

test replace_an_obsolete_entry_without_losing_its_neighbor { |ctx|
  let path = fp"{ctx.temp_root}/both.json"
  let fd = entry("fd", size: 91)
  let old = entry("rg", size: -1)
  let fresh = entry("rg")
  for obsolete in [json.encode(old)?, "null", "{}", "false"] {
    let before = json.encode({schema: 1, tools: {rg: old, fd}})?.replace(json.encode(old)?, with: obsolete)
    path.write(before)
    assert tool_cache.validated_entries(path) is Err(tool_cache.CacheError.Invalid)
    tool_lock.write_lock(path, "rg", fresh)?
    let entries = tool_cache.validated_entries(path)?
    assert entries.len() == 2
    assert entries.get("fd")?.require(tool_lock.LockedEntry)? == fd
    assert entries.get("rg")?.require(tool_lock.LockedEntry)? == fresh
    assert fs.stat(path, follow_symlinks: false)?.mode.bit_and(0o777) == 0o644
  }
}

test reject_bad_candidates_before_publishing { |ctx|
  let path = fp"{ctx.temp_root}/candidate.json"
  let before = json.encode({schema: 1, tools: {rg: entry("rg", size: 41)}})? + "\n\n"
  for existed in [false, true] {
    if existed {
      path.write(before)
      path.chmod(0o600)?
    }
    for bad in [entry("rg", size: -2), entry("rg", digest: "bad"), entry("fd")] {
      match tool_lock.write_lock(path, "rg", bad) {
        Err(tool_cache.CacheError.Invalid {message}) => assert message.starts_with(f"{path}: tools.rg")
        else => fail "bad replacement did not return a lock error"
      }
      assert path.exists()? == existed
      if existed {
        assert path.read_text()? == before
        assert fs.stat(path, follow_symlinks: false)?.mode.bit_and(0o777) == 0o600
      }
    }
  }
}

test preserve_bad_documents_and_unrelated_pins { |ctx|
  let path = fp"{ctx.temp_root}/unchanged.json"
  let fresh = entry("rg")
  let sibling = json.encode({schema: 1, tools: {rg: fresh, fd: entry("fd", size: -1)}})?
  for before in [sibling, "{", "{\"schema\":1.0,\"tools\":{}}", "{\"schema\":1,\"tools\":[]}",
                 "{\"schema\":1,\"tools\":{},\"extra\":1}"] {
    path.write(before)
    assert tool_lock.write_lock(path, "rg", fresh) is Err(tool_cache.CacheError.Invalid)
    assert path.read_text()? == before
  }
}
