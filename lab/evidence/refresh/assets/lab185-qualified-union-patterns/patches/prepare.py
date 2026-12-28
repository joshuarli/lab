from pathlib import Path
import difflib, hashlib, json, subprocess
root=Path(__file__).parent
paths=['src/sema/check/pattern.rs','src/sema/check/stmt.rs']
pre={p:(root/p).read_text() for p in paths}
post=pre.copy()
def sub(p,a,b):
    assert post[p].count(a)==1, (p,a[:150],post[p].count(a))
    post[p]=post[p].replace(a,b)
p,s=paths
sub(s,'    pub(super) error_families: &\'a FxHashMap<Name, super::ErrorFamilyInfo>,\n}', '''    pub(super) error_families: &'a FxHashMap<Name, super::ErrorFamilyInfo>,
    pub(super) error_family_identities: &'a FxHashMap<Name, Name>,
}''')
sub(s,"impl ExhaustivenessFacts<'_> {\n    /// The variant names",'''impl ExhaustivenessFacts<'_> {
    fn canonical_error_family(&self, spelling: Name) -> Name {
        self.error_family_identities.get(&spelling).copied().unwrap_or(spelling)
    }

    /// The only new domain: a resolved union of distinct, visible, closed
    /// nominal error families. Do not infer or unwrap a wider carrier.
    fn closed_error_union_members<'a>(&self, value_ty: &'a Type) -> Option<&'a [Type]> {
        let Type::Union(members) = value_ty else { return None };
        if members.len() < 2 { return None; }
        let mut distinct = FxHashSet::default();
        for member in members {
            let Type::ErrorFamily(family) = member else { return None };
            if self.canonical_error_family(*family) != *family
                || !distinct.insert(*family)
                || self.error_families.get(family).is_none_or(|info| info.variants.is_empty())
            {
                return None;
            }
        }
        Some(members)
    }

    /// A qualified error selector can name one member of the exact closed
    /// union. Match through the declared identity, not a spelling or shape.
    pub(super) fn closed_error_union_variant(
        &self, value_ty: &Type, spelling: Name, variant: Name,
    ) -> Option<Name> {
        let members = self.closed_error_union_members(value_ty)?;
        let family = self.canonical_error_family(spelling);
        let canonical = self.error_families.get(&family)?;
        let spelled = self.error_families.get(&spelling)?;
        if canonical != spelled
            || !canonical.variants.contains_key(&variant)
            || self.tag_variants.contains_key(&Name::dotted(spelling, variant))
            || !members.iter().any(|member| matches!(member, Type::ErrorFamily(name) if *name == family))
        {
            return None;
        }
        Some(family)
    }

    /// The variant names''')
sub(p,'            error_families: &self.error_families,\n        }','            error_families: &self.error_families,\n            error_family_identities: &self.error_family_identities,\n        }')
sub(p,'''                    Type::ErrorVariant {
                        family: actual_family,
                        variant: actual_variant,
                    } => *actual_family == self.canonical_error_family(*family) && actual_variant == variant,
                    _ => false,
                };
                if !type_matches {''','''                    Type::ErrorVariant {
                        family: actual_family,
                        variant: actual_variant,
                    } => *actual_family == self.canonical_error_family(*family) && actual_variant == variant,
                    Type::Union(_) if !pattern.kind.is_inferred_variant() => self
                        .exhaustiveness_facts()
                        .closed_error_union_variant(value_ty, *family, *variant)
                        .is_some(),
                    _ => false,
                };
                if !type_matches {''')
# Independent proof, deliberately do not touch VariantCoverage's bare names.
sub(s,'/// Returns true if a match on `value_ty` with the given arms is exhaustive —\n', '''// Additional totality proof for an explicitly checked nominal error payload.
// Do not generalize the existing pattern proof (e.g. record or tuple shapes,
// literals, facets and type validation can refuse a value).
fn closed_error_union_field_is_total(
    arena: &ArenaProgram,
    pattern: crate::syntax::arena::PatternId,
    facts: &ExhaustivenessFacts<'_>,
) -> bool {
    use crate::syntax::arena::ArenaPatternKind;
    match arena.arena.pattern(pattern).kind {
        ArenaPatternKind::Wildcard => true,
        ArenaPatternKind::Binding(name) => !facts.tag_variants.contains_key(&name)
            && !name.as_str().starts_with(|first: char| first.is_ascii_uppercase()),
        ArenaPatternKind::Group(child) | ArenaPatternKind::Alias { pattern: child, .. } =>
            closed_error_union_field_is_total(arena, child, facts),
        ArenaPatternKind::Alternation(items) => arena.arena.pattern_ids(items)
            .any(|child| closed_error_union_field_is_total(arena, child, facts)),
        _ => false,
    }
}

/// Additional sufficient coverage for the exact resolved closed domain.
/// Only unguarded patterns are supplied by existing match callers. Prefix
/// reachability and full-arm termination still use the same predicate.
/// None means this proof is inapplicable; Some(empty) proves completeness.
/// A recognized but partial explicit variant leaves its canonical pair missing.
pub(super) fn missing_closed_error_union_variants_arena(
    arena: &ArenaProgram,
    value_ty: &Type,
    patterns: impl Iterator<Item = crate::syntax::arena::PatternId>,
    facts: &ExhaustivenessFacts<'_>,
) -> Option<Vec<String>> {
    use crate::syntax::arena::ArenaPatternKind;
    let members = facts.closed_error_union_members(value_ty)?;
    let mut covered_pairs = FxHashSet::default();
    let mut covered_families = FxHashSet::default();
    let mut recognized = false;
    let mut pending: Vec<_> = patterns.collect();
    while let Some(pattern) = pending.pop() {
        let node = arena.arena.pattern(pattern);
        match node.kind {
            ArenaPatternKind::Group(child) | ArenaPatternKind::Alias { pattern: child, .. } => pending.push(child),
            ArenaPatternKind::Alternation(items) => pending.extend(arena.arena.pattern_ids(items)),
            ArenaPatternKind::ErrorVariant { family, variant, fields } => {
                if node.kind.is_inferred_variant() { return None; }
                let family = facts.closed_error_union_variant(value_ty, family, variant)?;
                let declared = facts.error_families.get(&family)?.variants.get(&variant)?;
                let mut names = FxHashSet::default();
                let mut total = true;
                for field in arena.arena.pattern_fields(fields) {
                    if !names.insert(field.name) || declared.fields.get(&field.name).is_none() {
                        return None;
                    }
                    total &= closed_error_union_field_is_total(arena, field.pattern, facts);
                }
                recognized = true;
                if total { covered_pairs.insert((family, variant)); }
            }
            ArenaPatternKind::TestName { .. } | ArenaPatternKind::Type { .. } => {
                // Existing checked full-family selectors may combine with
                // the additional pair proof. Do not count an ErrorVariant
                // test (different syntax), facet or open/dynamic carrier.
                let tested = facts.pattern_types.get(&pattern);
                for member in members {
                    if tested.is_some_and(|tested| match tested {
                        Type::ErrorFamily(_) => tested == member,
                        Type::Union(tested) => tested.iter().all(|ty| members.contains(ty))
                            && tested.contains(member),
                        _ => false,
                    }) {
                        let Type::ErrorFamily(family) = member else { return None };
                        covered_families.insert(*family);
                    }
                }
            }
            _ => {}
        }
    }
    if !recognized { return None; }
    let mut missing = Vec::new();
    for member in members {
        let Type::ErrorFamily(family) = member else { return None };
        if covered_families.contains(family) { continue; }
        for variant in facts.error_families.get(family)?.variants.keys() {
            if !covered_pairs.contains(&(*family, *variant)) {
                missing.push(format!("{family}.{variant}"));
            }
        }
    }
    Some(missing)
}

/// Returns true if a match on `value_ty` with the given arms is exhaustive —
''')
sub(s,'''    // Patterns match the value, which is a value of the base type.
    let value_ty = value_ty.unvalidated();
    let tag_variants = facts.tag_variants;''','''    // Existing proofs match a value of the base type. The additional exact
    // union proof deliberately uses the original checked domain instead.
    let original_value_ty = value_ty;
    let value_ty = value_ty.unvalidated();
    let tag_variants = facts.tag_variants;''')
sub(s,'''    for pattern in patterns {
        if matches!(value_ty, Type::Union(_)) {''','''    for pattern in patterns.iter().copied() {
        if matches!(value_ty, Type::Union(_)) {''')
sub(s,'''        // A union is covered when each member has a type test that accepts it.
        Type::Union(members) => members
            .iter()
            .all(|member| tested.iter().any(|tested| member.matches_expected(tested))),''','''        // The existing checked type-test proof wins. A closed nominal
        // error-family union can additionally cover all canonical pairs.
        Type::Union(members) => members
            .iter()
            .all(|member| tested.iter().any(|tested| member.matches_expected(tested)))
            || missing_closed_error_union_variants_arena(
                arena, original_value_ty, patterns.iter().copied(), facts,
            ).is_some_and(|missing| missing.is_empty()),''')
# After ordinary failure only, refine the diagnostic. Never change earlier
# ordinary proof or report a gap after a catchall/complete type test.
sub(p,'''        if let Some(missing) = self.missing_union_members_arena(arena, value_ty, &arm_patterns) {
            self.diagnostics.push(
                Diagnostic::error(format!(
                    "non-exhaustive match: missing member(s) `{missing}`"
                ))
                .with_code(DiagnosticCode::CheckNonExhaustiveMatch)
                .with_label(crate::diagnostic::Label::primary(
                    span,
                    format!("not every member of {value_ty} is handled"),
                ))''','''        if let Some(missing) = self.missing_union_members_arena(arena, value_ty, &arm_patterns) {
            let exact_variants = super::stmt::missing_closed_error_union_variants_arena(
                arena, value_ty, arm_patterns.iter().map(|(pattern, _)| *pattern), &self.exhaustiveness_facts(),
            ).filter(|missing| !missing.is_empty());
            let (kind, missing) = exact_variants.map_or(("member", missing), |variants| ("variant", variants.join(", ")));
            self.diagnostics.push(
                Diagnostic::error(format!(
                    "non-exhaustive match: missing {kind}(s) `{missing}`"
                ))
                .with_code(DiagnosticCode::CheckNonExhaustiveMatch)
                .with_label(crate::diagnostic::Label::primary(
                    span,
                    format!("not every {kind} of {value_ty} is handled"),
                ))''')
sub(p,'''            format!("value-producing match must be exhaustive: missing member(s) `{missing}`")
        } else if value_ty.is_result() {''','''            let exact_variants = super::stmt::missing_closed_error_union_variants_arena(
                arena, value_ty, arm_patterns.iter().map(|(pattern, _)| *pattern), &self.exhaustiveness_facts(),
            ).filter(|missing| !missing.is_empty());
            let (kind, missing) = exact_variants.map_or(("member", missing), |variants| ("variant", variants.join(", ")));
            format!("value-producing match must be exhaustive: missing {kind}(s) `{missing}`")
        } else if value_ty.is_result() {''')
sub(p,'''                    "handle each missing member, or end the match with `else =>` as the deliberate catch-all",
                ),''','''                    format!("handle each missing {kind}, or end the match with `else =>` as the deliberate catch-all"),
                ),''')
new=root/'candidate';new.mkdir(exist_ok=True)
ident={}
patch=''
for path in paths:
    q=new/path;q.parent.mkdir(parents=True,exist_ok=True);q.write_text(post[path]);
    patch+=''.join(difflib.unified_diff(pre[path].splitlines(keepends=True),post[path].splitlines(keepends=True),fromfile='a/'+path,tofile='b/'+path))
    ident[path]={'before_git_blob':subprocess.check_output(['git','hash-object',str(root/path)],text=True).strip(),'after_git_blob':subprocess.check_output(['git','hash-object',str(q)],text=True).strip(),'before_sha256':hashlib.sha256(pre[path].encode()).hexdigest(),'after_sha256':hashlib.sha256(post[path].encode()).hexdigest()}
(root/'source.patch').write_text(patch)
(root/'source-identities.json').write_text(json.dumps(ident,indent=2)+'\n')
