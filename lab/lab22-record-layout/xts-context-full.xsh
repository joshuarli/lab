## Every current CursorContext field is seeded and compared by its actual type.
## The synthetic state is intentionally not fed into the parser: the ordinary
## scanner/dataflow witness is xts-ownership.xsh. This isolates representation.
use src.core.model
use src.scanner.scanner

type ContextCopies = {before: scanner.Cursor, changed: scanner.Cursor, restored: scanner.Cursor}
pure ownership_context_seed() -> scanner.CursorContext {
  let span = model.Span(start: 5, end: 19)
  let target = model.NamedType(["SeedTarget"], [])
  let arity = scanner.DecoratorArity(total: 2, required: 1, rest: true, void_spare: true)
  scanner.CursorContext(
    function_depth: 11, async_context: 3, arrow_parameters: true,
    declaration_initializer: true, yield_context: 1, static_block: true,
    class_depth: 13, ambient_depth: 17, block_depth: 19, brace_lists: 23,
    void_names: ["voidName"], void_callables: ["voidCallable"],
    private_uses: [scanner.PrivateUse(name: "private", written: "#private", span:)],
    module_level: true, loop_depth: 29, labels: ["label"], loop_labels: ["loopLabel"],
    switch_depth: 31, super_kind: 2, super_calls: 37, template_breaks: [41],
    escaped_keywords: 43, module_await: true,
    defaults: [scanner.DefaultExport(form: .ValueDefault, start: 47, span:)],
    script: true, infers: true, bound: ["seedBound"], type_params: ["seedTypeParam"],
    type_aliases: ["seedAlias"], enum_names: ["seedEnum"], value_names: ["seedValue"],
    zero_functions: ["seedZero"], index_named_spans: [span], index_named_names: ["seedIndex"],
    import_types: [model.ImportTypeSite(specifier: "./seed", start: 53)],
    known: {seedKnown: model.Folded(number: 59, text: null, beyond: true, float: null)},
    super_key_call: true, super_key_property: false, namespace_body: true,
    default_classes: ["seedDefaultClass"], class_names: ["seedClass"],
    declared_functions: [scanner.DeclaredFunction(name: "seedFn", arity:, params: [.Fine], result: arity, result_params: [.Never], returns: target)],
    class_decorators: [scanner.ClassDecoratorSite(shape: .NameExpr, at: 61, start: 67, name: "SeedDecorator", arity:, params: [.FunctionObject], class_name: "SeedClass",
      statics: [scanner.StaticMemberShape(name: "seedStatic", kind: .StaticMethod, result: target, returns_instance: true)])],
    await_names: [scanner.AwaitTarget(span:, name: "seedAwait", scopes: [71], narrowed: true)],
    typed_names: [scanner.TypedName(name: "seedTyped", target:, scopes: [73])],
    callables: [scanner.ScopedBinding(name: "seedCallable", scopes: [79])],
    typeof_satisfies: [scanner.TypeofSatisfies(span:, name: "seedTypeof", kind: "string", scopes: [83])],
    yield_star_sites: [scanner.YieldStarSite(span:, name: "seedYield", scopes: [89])],
    satisfies_sites: [scanner.SatisfiesSite(span:, name: "seedSatisfies", target:, scopes: [97])],
    then_receivers: [scanner.ThenReceiver(owner: "seedThen", type_parameters: ["T"], receiver: target)],
    member_decorators: [scanner.MemberDecoratorSite(shape: .CallExpr, start: 101, name: "seedMember")],
    scopes: [103], function_scope: [107], next_scope: 109,
    bindings: [scanner.ScopedBinding(name: "seedBinding", scopes: [113])],
    destructured_sites: [scanner.DestructuredSite(pattern: .NamePattern("seedDestructure"), source: "seedSource", scopes: [127])],
    narrowed: ["seedNarrowed"]
  )

}

pure ownership_context_restore(input: scanner.Cursor) -> ContextCopies {
  let before = input
  var changed = input
  changed.context.function_depth += 1
  changed.context.async_context = 2
  changed.context.yield_context = 2
  changed.context.static_block = false
  changed.context.module_level = false
  changed.context.loop_depth += 1
  changed.context.labels += ["newLabel"]
  changed.context.loop_labels += ["newLoopLabel"]
  changed.context.switch_depth += 1
  changed.context.super_kind = 3
  changed.context.super_key_call = false
  changed.context.super_key_property = true
  changed.context.super_calls += 1
  changed.context.scopes += [131]
  changed.context.function_scope += [137]
  changed.context.narrowed += ["newNarrowed"]
  changed.context.bindings += [scanner.ScopedBinding(name: "newBinding", scopes: [139])]
  changed.context.typed_names += [scanner.TypedName(name: "newTyped", target: .NamedType(["After"], []), scopes: [149])]
  changed.context.type_params += ["NewType"]
  changed.context.known["newKnown"] = model.Folded(number: 151, text: null)
  changed.context.escaped_keywords += 1
  changed.context.next_scope += 1
  let restored = {...changed, context: {...changed.context,
    function_depth: before.context.function_depth, async_context: before.context.async_context, yield_context: before.context.yield_context,
    module_level: before.context.module_level, static_block: before.context.static_block, loop_depth: before.context.loop_depth,
    labels: before.context.labels, loop_labels: before.context.loop_labels, switch_depth: before.context.switch_depth,
    super_kind: before.context.super_kind, super_key_call: before.context.super_key_call, super_key_property: before.context.super_key_property,
    super_calls: before.context.super_calls, scopes: before.context.scopes, function_scope: before.context.function_scope, narrowed: before.context.narrowed
  }}
  {before, changed, restored}
}

let original = scanner.first(model.Source(id: model.FileId(11), name: "seed.ts", text: "seed"))
let expected_seed: scanner.CursorContext = {
  let span = model.Span(start: 5, end: 19)
  let target = model.NamedType(["SeedTarget"], [])
  let arity = scanner.DecoratorArity(total: 2, required: 1, rest: true, void_spare: true)
  scanner.CursorContext(
    function_depth: 11, async_context: 3, arrow_parameters: true,
    declaration_initializer: true, yield_context: 1, static_block: true,
    class_depth: 13, ambient_depth: 17, block_depth: 19, brace_lists: 23,
    void_names: ["voidName"], void_callables: ["voidCallable"],
    private_uses: [scanner.PrivateUse(name: "private", written: "#private", span:)],
    module_level: true, loop_depth: 29, labels: ["label"], loop_labels: ["loopLabel"],
    switch_depth: 31, super_kind: 2, super_calls: 37, template_breaks: [41],
    escaped_keywords: 43, module_await: true,
    defaults: [scanner.DefaultExport(form: .ValueDefault, start: 47, span:)],
    script: true, infers: true, bound: ["seedBound"], type_params: ["seedTypeParam"],
    type_aliases: ["seedAlias"], enum_names: ["seedEnum"], value_names: ["seedValue"],
    zero_functions: ["seedZero"], index_named_spans: [span], index_named_names: ["seedIndex"],
    import_types: [model.ImportTypeSite(specifier: "./seed", start: 53)],
    known: {seedKnown: model.Folded(number: 59, text: null, beyond: true, float: null)},
    super_key_call: true, super_key_property: false, namespace_body: true,
    default_classes: ["seedDefaultClass"], class_names: ["seedClass"],
    declared_functions: [scanner.DeclaredFunction(name: "seedFn", arity:, params: [.Fine], result: arity, result_params: [.Never], returns: target)],
    class_decorators: [scanner.ClassDecoratorSite(shape: .NameExpr, at: 61, start: 67, name: "SeedDecorator", arity:, params: [.FunctionObject], class_name: "SeedClass",
      statics: [scanner.StaticMemberShape(name: "seedStatic", kind: .StaticMethod, result: target, returns_instance: true)])],
    await_names: [scanner.AwaitTarget(span:, name: "seedAwait", scopes: [71], narrowed: true)],
    typed_names: [scanner.TypedName(name: "seedTyped", target:, scopes: [73])],
    callables: [scanner.ScopedBinding(name: "seedCallable", scopes: [79])],
    typeof_satisfies: [scanner.TypeofSatisfies(span:, name: "seedTypeof", kind: "string", scopes: [83])],
    yield_star_sites: [scanner.YieldStarSite(span:, name: "seedYield", scopes: [89])],
    satisfies_sites: [scanner.SatisfiesSite(span:, name: "seedSatisfies", target:, scopes: [97])],
    then_receivers: [scanner.ThenReceiver(owner: "seedThen", type_parameters: ["T"], receiver: target)],
    member_decorators: [scanner.MemberDecoratorSite(shape: .CallExpr, start: 101, name: "seedMember")],
    scopes: [103], function_scope: [107], next_scope: 109,
    bindings: [scanner.ScopedBinding(name: "seedBinding", scopes: [113])],
    destructured_sites: [scanner.DestructuredSite(pattern: .NamePattern("seedDestructure"), source: "seedSource", scopes: [127])],
    narrowed: ["seedNarrowed"]
  )
}
let seed = ownership_context_seed()
assert seed == expected_seed
let input = {...original, context: seed}
let copies = ownership_context_restore(input)
let before = copies.before.context
let changed = copies.changed.context
let restored = copies.restored.context
assert copies.before == input
assert copies.changed.source == input.source and copies.changed.previous_end == input.previous_end
assert copies.changed.start == input.start and copies.changed.end == input.end
assert copies.changed.kind == input.kind and copies.changed.text == input.text and copies.changed.newline == input.newline
assert copies.changed.diagnostics == input.diagnostics and copies.changed.directives == input.directives and copies.changed.deferred == input.deferred
assert copies.restored == {...copies.changed, context: restored}
assert changed.function_depth == seed.function_depth + 1 and changed.async_context == 2 and changed.yield_context == 2
assert !changed.static_block and !changed.module_level
assert changed.loop_depth == seed.loop_depth + 1 and changed.switch_depth == seed.switch_depth + 1
assert changed.labels == [@seed.labels, "newLabel"] and changed.loop_labels == [@seed.loop_labels, "newLoopLabel"]
assert changed.super_kind == 3 and !changed.super_key_call and changed.super_key_property and changed.super_calls == seed.super_calls + 1
assert changed.scopes == [@seed.scopes, 131] and changed.function_scope == [@seed.function_scope, 137]
assert changed.narrowed == [@seed.narrowed, "newNarrowed"]
assert changed.bindings == [@seed.bindings, scanner.ScopedBinding(name: "newBinding", scopes: [139])]
assert changed.typed_names == [@seed.typed_names, scanner.TypedName(name: "newTyped", target: .NamedType(["After"], []), scopes: [149])]
assert changed.type_params == [@seed.type_params, "NewType"]
assert changed.known.len() == seed.known.len() + 1 and changed.known["seedKnown"] == seed.known["seedKnown"]
assert changed.known["newKnown"].number == 151
assert changed.escaped_keywords == 44 and changed.next_scope == 110
assert seed.function_depth == expected_seed.function_depth
assert before.function_depth == expected_seed.function_depth
assert restored.function_depth == seed.function_depth
assert seed.async_context == expected_seed.async_context
assert before.async_context == expected_seed.async_context
assert restored.async_context == seed.async_context
assert seed.arrow_parameters == expected_seed.arrow_parameters
assert before.arrow_parameters == expected_seed.arrow_parameters
assert changed.arrow_parameters == seed.arrow_parameters
assert restored.arrow_parameters == changed.arrow_parameters
assert seed.declaration_initializer == expected_seed.declaration_initializer
assert before.declaration_initializer == expected_seed.declaration_initializer
assert changed.declaration_initializer == seed.declaration_initializer
assert restored.declaration_initializer == changed.declaration_initializer
assert seed.yield_context == expected_seed.yield_context
assert before.yield_context == expected_seed.yield_context
assert restored.yield_context == seed.yield_context
assert seed.static_block == expected_seed.static_block
assert before.static_block == expected_seed.static_block
assert restored.static_block == seed.static_block
assert seed.class_depth == expected_seed.class_depth
assert before.class_depth == expected_seed.class_depth
assert changed.class_depth == seed.class_depth
assert restored.class_depth == changed.class_depth
assert seed.ambient_depth == expected_seed.ambient_depth
assert before.ambient_depth == expected_seed.ambient_depth
assert changed.ambient_depth == seed.ambient_depth
assert restored.ambient_depth == changed.ambient_depth
assert seed.block_depth == expected_seed.block_depth
assert before.block_depth == expected_seed.block_depth
assert changed.block_depth == seed.block_depth
assert restored.block_depth == changed.block_depth
assert seed.brace_lists == expected_seed.brace_lists
assert before.brace_lists == expected_seed.brace_lists
assert changed.brace_lists == seed.brace_lists
assert restored.brace_lists == changed.brace_lists
assert seed.void_names == expected_seed.void_names
assert before.void_names == expected_seed.void_names
assert changed.void_names == seed.void_names
assert restored.void_names == changed.void_names
assert seed.void_callables == expected_seed.void_callables
assert before.void_callables == expected_seed.void_callables
assert changed.void_callables == seed.void_callables
assert restored.void_callables == changed.void_callables
assert seed.private_uses == expected_seed.private_uses
assert before.private_uses == expected_seed.private_uses
assert changed.private_uses == seed.private_uses
assert restored.private_uses == changed.private_uses
assert seed.module_level == expected_seed.module_level
assert before.module_level == expected_seed.module_level
assert restored.module_level == seed.module_level
assert seed.loop_depth == expected_seed.loop_depth
assert before.loop_depth == expected_seed.loop_depth
assert restored.loop_depth == seed.loop_depth
assert seed.labels == expected_seed.labels
assert before.labels == expected_seed.labels
assert restored.labels == seed.labels
assert seed.loop_labels == expected_seed.loop_labels
assert before.loop_labels == expected_seed.loop_labels
assert restored.loop_labels == seed.loop_labels
assert seed.switch_depth == expected_seed.switch_depth
assert before.switch_depth == expected_seed.switch_depth
assert restored.switch_depth == seed.switch_depth
assert seed.super_kind == expected_seed.super_kind
assert before.super_kind == expected_seed.super_kind
assert restored.super_kind == seed.super_kind
assert seed.super_calls == expected_seed.super_calls
assert before.super_calls == expected_seed.super_calls
assert restored.super_calls == seed.super_calls
assert seed.template_breaks == expected_seed.template_breaks
assert before.template_breaks == expected_seed.template_breaks
assert changed.template_breaks == seed.template_breaks
assert restored.template_breaks == changed.template_breaks
assert seed.escaped_keywords == expected_seed.escaped_keywords
assert before.escaped_keywords == expected_seed.escaped_keywords
assert restored.escaped_keywords == changed.escaped_keywords
assert seed.module_await == expected_seed.module_await
assert before.module_await == expected_seed.module_await
assert changed.module_await == seed.module_await
assert restored.module_await == changed.module_await
assert seed.defaults == expected_seed.defaults
assert before.defaults == expected_seed.defaults
assert changed.defaults == seed.defaults
assert restored.defaults == changed.defaults
assert seed.script == expected_seed.script
assert before.script == expected_seed.script
assert changed.script == seed.script
assert restored.script == changed.script
assert seed.infers == expected_seed.infers
assert before.infers == expected_seed.infers
assert changed.infers == seed.infers
assert restored.infers == changed.infers
assert seed.bound == expected_seed.bound
assert before.bound == expected_seed.bound
assert changed.bound == seed.bound
assert restored.bound == changed.bound
assert seed.type_params == expected_seed.type_params
assert before.type_params == expected_seed.type_params
assert restored.type_params == changed.type_params
assert seed.type_aliases == expected_seed.type_aliases
assert before.type_aliases == expected_seed.type_aliases
assert changed.type_aliases == seed.type_aliases
assert restored.type_aliases == changed.type_aliases
assert seed.enum_names == expected_seed.enum_names
assert before.enum_names == expected_seed.enum_names
assert changed.enum_names == seed.enum_names
assert restored.enum_names == changed.enum_names
assert seed.value_names == expected_seed.value_names
assert before.value_names == expected_seed.value_names
assert changed.value_names == seed.value_names
assert restored.value_names == changed.value_names
assert seed.zero_functions == expected_seed.zero_functions
assert before.zero_functions == expected_seed.zero_functions
assert changed.zero_functions == seed.zero_functions
assert restored.zero_functions == changed.zero_functions
assert seed.index_named_spans == expected_seed.index_named_spans
assert before.index_named_spans == expected_seed.index_named_spans
assert changed.index_named_spans == seed.index_named_spans
assert restored.index_named_spans == changed.index_named_spans
assert seed.index_named_names == expected_seed.index_named_names
assert before.index_named_names == expected_seed.index_named_names
assert changed.index_named_names == seed.index_named_names
assert restored.index_named_names == changed.index_named_names
assert seed.import_types == expected_seed.import_types
assert before.import_types == expected_seed.import_types
assert changed.import_types == seed.import_types
assert restored.import_types == changed.import_types
assert seed.known == expected_seed.known
assert before.known == expected_seed.known
assert restored.known == changed.known
assert seed.super_key_call == expected_seed.super_key_call
assert before.super_key_call == expected_seed.super_key_call
assert restored.super_key_call == seed.super_key_call
assert seed.super_key_property == expected_seed.super_key_property
assert before.super_key_property == expected_seed.super_key_property
assert restored.super_key_property == seed.super_key_property
assert seed.namespace_body == expected_seed.namespace_body
assert before.namespace_body == expected_seed.namespace_body
assert changed.namespace_body == seed.namespace_body
assert restored.namespace_body == changed.namespace_body
assert seed.default_classes == expected_seed.default_classes
assert before.default_classes == expected_seed.default_classes
assert changed.default_classes == seed.default_classes
assert restored.default_classes == changed.default_classes
assert seed.class_names == expected_seed.class_names
assert before.class_names == expected_seed.class_names
assert changed.class_names == seed.class_names
assert restored.class_names == changed.class_names
assert seed.declared_functions == expected_seed.declared_functions
assert before.declared_functions == expected_seed.declared_functions
assert changed.declared_functions == seed.declared_functions
assert restored.declared_functions == changed.declared_functions
assert seed.class_decorators == expected_seed.class_decorators
assert before.class_decorators == expected_seed.class_decorators
assert changed.class_decorators == seed.class_decorators
assert restored.class_decorators == changed.class_decorators
assert seed.await_names == expected_seed.await_names
assert before.await_names == expected_seed.await_names
assert changed.await_names == seed.await_names
assert restored.await_names == changed.await_names
assert seed.typed_names == expected_seed.typed_names
assert before.typed_names == expected_seed.typed_names
assert restored.typed_names == changed.typed_names
assert seed.callables == expected_seed.callables
assert before.callables == expected_seed.callables
assert changed.callables == seed.callables
assert restored.callables == changed.callables
assert seed.typeof_satisfies == expected_seed.typeof_satisfies
assert before.typeof_satisfies == expected_seed.typeof_satisfies
assert changed.typeof_satisfies == seed.typeof_satisfies
assert restored.typeof_satisfies == changed.typeof_satisfies
assert seed.yield_star_sites == expected_seed.yield_star_sites
assert before.yield_star_sites == expected_seed.yield_star_sites
assert changed.yield_star_sites == seed.yield_star_sites
assert restored.yield_star_sites == changed.yield_star_sites
assert seed.satisfies_sites == expected_seed.satisfies_sites
assert before.satisfies_sites == expected_seed.satisfies_sites
assert changed.satisfies_sites == seed.satisfies_sites
assert restored.satisfies_sites == changed.satisfies_sites
assert seed.then_receivers == expected_seed.then_receivers
assert before.then_receivers == expected_seed.then_receivers
assert changed.then_receivers == seed.then_receivers
assert restored.then_receivers == changed.then_receivers
assert seed.member_decorators == expected_seed.member_decorators
assert before.member_decorators == expected_seed.member_decorators
assert changed.member_decorators == seed.member_decorators
assert restored.member_decorators == changed.member_decorators
assert seed.scopes == expected_seed.scopes
assert before.scopes == expected_seed.scopes
assert restored.scopes == seed.scopes
assert seed.function_scope == expected_seed.function_scope
assert before.function_scope == expected_seed.function_scope
assert restored.function_scope == seed.function_scope
assert seed.next_scope == expected_seed.next_scope
assert before.next_scope == expected_seed.next_scope
assert restored.next_scope == changed.next_scope
assert seed.bindings == expected_seed.bindings
assert before.bindings == expected_seed.bindings
assert restored.bindings == changed.bindings
assert seed.destructured_sites == expected_seed.destructured_sites
assert before.destructured_sites == expected_seed.destructured_sites
assert changed.destructured_sites == seed.destructured_sites
assert restored.destructured_sites == changed.destructured_sites
assert seed.narrowed == expected_seed.narrowed
assert before.narrowed == expected_seed.narrowed
assert restored.narrowed == seed.narrowed

print "xts full context ownership ok"
