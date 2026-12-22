##! Exercise mold lock compatibility through the public writer, validator and install plan.

use tool_cache
use tool_lock

const ARM = "aarch64-unknown-linux-musl"
const X86 = "x86_64-unknown-linux-musl"
const DIGEST = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"

pure mold_entry(version: Str, name: Str) -> tool_lock.LockedEntry {
  let pin = tool_lock.Pin(name:, sha256: DIGEST, size: 451)
  tool_lock.LockedEntry(product: "mold", repository: "joshuarli/mold", tag: "mold-legacy", version:, assets: {[ARM]: pin})
}

test round_trip_names_and_versions { |ctx|
  let path = fp"{ctx.temp_root}/lock.json"
  for version in ["3.0.0", "3.tar.xz", "3.1.0-rc.2"] {
    let stem = f"mold-{version}-aarch64-linux-musl.tar"
    assert tool_cache.expected_asset("mold", version, ARM)? == stem + ".xz"
    for suffix in [".gz", ".xz"] {
      let name = stem + suffix
      tool_lock.write_lock(path, "mold", mold_entry(version, name))?
      let item = tool_cache.installation_asset(path, "mold", ARM)?
      assert item.name == name
      assert item.url == "https://github.com/joshuarli/mold/releases/download/mold-legacy/" + name
      assert item.size == 451 and item.sha256 == DIGEST
      assert tool_cache.cache_key(path, ["mold"], ARM)?.byte_len() == 64
    }
  }
}

test mixed_archives { |ctx|
  let path = fp"{ctx.temp_root}/lock.json"
  let arm = "mold-3.1-aarch64-linux-musl.tar.xz"
  let x86 = "mold-3.1-x86_64-linux-musl.tar.gz"
  let entry = mold_entry("3.1", arm)
  let more = entry.assets.set(X86, tool_lock.Pin(name: x86, size: 92, sha256: DIGEST))
  path.write(json.encode({schema: 1, tools: {mold: {...entry, assets: more}}})?)
  assert tool_cache.installation_asset(path, "mold", X86)?.name == x86
  assert tool_cache.installation_asset(path, "mold", ARM)?.name == arm
}

test mismatched_names_and_bad_integrity { |ctx|
  let path = fp"{ctx.temp_root}/lock.json"
  for name in ["mold-3.0-x86_64-linux-musl.tar.gz", "mold-3.0-aarch64-linux-musl.tar.bz2",
               "mold-3.1-aarch64-linux-musl.tar.gz", "mold-3.0-aarch64-linux-musl.tar.gz.bak",
               "mold-3.0-aarch64-linux-musl.tar.gz.tar.gz", "other-3.0-aarch64-linux-musl.tar.gz",
               "mold-3.0-aarch64-linux-musl.tar.GZ", "anything.gz"] {
    path.write(json.encode({schema: 1, tools: {mold: mold_entry("3.0", name)}})?)
    assert tool_cache.validated_entries(path) is Err(tool_cache.CacheError.Invalid)
  }
  let old = mold_entry("3.0", "mold-3.0-aarch64-linux-musl.tar.gz")
  let contents = json.encode({schema: 1, tools: {mold: old}})?
  path.write(contents.replace(DIGEST, with: "bad"))
  assert tool_cache.validated_entries(path) is Err(tool_cache.CacheError.Invalid)
  path.write(contents.replace("451", with: "-1"))
  assert tool_cache.validated_entries(path) is Err(tool_cache.CacheError.Invalid)
}

test only_mold_uses_gzip { |ctx|
  let path = fp"{ctx.temp_root}/lock.json"
  for tool in ["rg", "cmake", "shuck"] {
    let version = if tool == "cmake" { "4.1" } else { "" }
    let canonical = tool_cache.expected_asset(tool, version, ARM)?
    let pin = tool_lock.Pin(name: canonical, sha256: DIGEST, size: 1)
    let entry = tool_lock.LockedEntry(product: tool, repository: tool_cache.release_rules(tool)?.repository,
                                    tag: "release", version:, assets: {[ARM]: pin})
    let text = json.encode({schema: 1, tools: {[tool]: entry}})?
    path.write(text)
    assert tool_cache.installation_asset(path, tool, ARM)?.name == canonical
    path.write(text.replace(".tar.xz", with: ".tar.gz"))
    assert tool_cache.validated_entries(path) is Err(tool_cache.CacheError.Invalid)
  }
}
