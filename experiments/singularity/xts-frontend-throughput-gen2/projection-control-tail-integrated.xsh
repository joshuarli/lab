
pure global_library(decls: environment_cache.Declarations, roots: List[Str]) -> LibraryTypes {
  global_library_with_cache(decls, roots, LibraryTypes(interfaces: {}, aliases: {}), 192)
}

# Private qualification of the actual internal fetch path, using declaration codecs.
pure projection_control_sources() -> List[model.Source] {
  var declarations: List[Str] = []
  var a: List[Str] = []
  var b: List[Str] = []
  for i in range(99) {
    a += [f"Alpha{i}"]
    b += [f"Beta{i}"]
    declarations += [f"interface Alpha{i} {{}}", f"interface Beta{i} {{}}"]
  }
  declarations += ["interface RootA extends " + a.join(", ") + " {}", "interface RootB extends " + b.join(", ") + " {}", "interface Unrelated {}", "type ExtraAlias = RootB;"]
  declarations += ["type CycleA = CycleB;", "type CycleB = CycleA;", "interface Overlap extends RootA, Alpha0 {}"]
  declarations += ["interface MissingFirst extends AbsentName, " + a.join(", ") + ", " + b.join(", ") + " {}"]
  [model.Source(id: model.FileId(991), name: "lib.projection.d.ts", text: declarations.join("\n"))]
}

pure projection_control() -> Unit {
  let sources = projection_control_sources()
  let declarations = environment_cache.parsed_declarations(sources)
  let env = environment.scan(sources)
  let source = model.Source(id: model.FileId(992), name: "empty.ts", text: "")
  let entry = model.Parsed(source:, statements: [], diagnostics: [])
  let scope = ModelScope(names: {}, interfaces: {}, aliases: {}, parameters: [], env:)
  let uncached = EntryEnv(file: source.id, entry:, text: "", objects: {}, overloads: {}, functions: {}, export_names: {}, exports: {}, types: {}, entry_types: LibraryTypes(interfaces: {}, aliases: {}), scope:, ids: {}, shapes: {}, handlers: {}, locals: {}, declarations:, env:, global_types: GlobalCache())
  let first = fetch_global_library(uncached, ["RootA"])
  assert first.types.closed and first.types.interfaces.len() == 100, "RootA closure fixture"
  let second = fetch_global_library({...uncached, global_types: first.cache}, ["RootB"])
  assert second.types.closed and second.types.interfaces.len() == 100, "RootB closure fixture"
  let third = fetch_global_library({...uncached, global_types: second.cache}, ["Unrelated"])
  let warm = {...uncached, global_types: third.cache}
  let single = fetch_global_library(warm, ["RootA"]).types
  let direct_single = global_library(declarations, ["RootA"])
  assert single == direct_single, f"single-root projection mismatch: warm={single.interfaces.len()} cold={direct_single.interfaces.len()}"
  for roots in [["RootA", "RootB"], ["RootB", "RootA"], ["RootA", "RootA", "RootB"], ["MissingFirst"], ["AbsentName", "RootA", "RootB"]] {
    let fresh = global_library(declarations, roots)
    let cached = fetch_global_library(warm, roots).types
    assert cached == fresh, f"ordered rooted projection mismatch: {roots.join(",")}, warm={cached.interfaces.len()} cold={fresh.interfaces.len()}"
  }
  let reversed = fetch_global_library(uncached, ["RootB"])
  let then_a = fetch_global_library({...uncached, global_types: reversed.cache}, ["RootA"])
  let warm_reverse = {...uncached, global_types: then_a.cache}
  assert fetch_global_library(warm_reverse, ["RootA", "RootB"]).types == global_library(declarations, ["RootA", "RootB"])
  let truncated = fetch_global_library(warm, ["MissingFirst"])
  assert !truncated.types.closed and truncated.types.interfaces.len() == 191, "missing head consumes one of 192 visits"
  assert fetch_global_library({...warm, global_types: truncated.cache}, ["MissingFirst"]).types == truncated.types
  let alias = fetch_global_library(uncached, ["ExtraAlias"])
  assert alias.types.closed and alias.types.aliases.len() == 1 and alias.types.interfaces.len() == 100
  let cycle = fetch_global_library({...uncached, global_types: alias.cache}, ["CycleA"])
  assert cycle.types.closed and cycle.types.aliases.len() == 2 and cycle.types.interfaces.is_empty()
  let overlap = fetch_global_library({...uncached, global_types: cycle.cache}, ["Overlap", "RootA"])
  assert overlap.types == global_library(declarations, ["Overlap", "RootA"])
  assert overlap.types.closed and overlap.types.interfaces.len() == 101
  let later = fetch_global_library({...uncached, global_types: overlap.cache}, ["ExtraAlias", "RootA"])
  assert later.types == global_library(declarations, ["ExtraAlias", "RootA"])
  assert fetch_global_library({...uncached, global_types: later.cache}, ["CycleA"]).types == cycle.types
  assert fetch_global_library({...uncached, global_types: later.cache}, ["ExtraAlias"]).types == alias.types
  assert first.cache.interfaces.len() == 100 and "RootB" not in first.cache.interfaces
  assert first.types == direct_single and "Unrelated" not in first.types.interfaces

}
projection_control()
print "rooted declaration projection controls passed"
