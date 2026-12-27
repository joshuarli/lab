"""Generate detached diffs only from exact verified preimages, never edit products."""
from pathlib import Path
import hashlib,subprocess,difflib,json,sys
HERE=Path(__file__).resolve().parent
XSH=Path(sys.argv[1]).resolve()
SQL=Path(sys.argv[2]).resolve()
OUT=Path(sys.argv[3]).resolve()
OUT.mkdir(parents=True,exist_ok=True)
preimages={}
def read(root,path,expected):
    b=(root/path).read_bytes()
    got=hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
    assert got==expected,(path,got,expected)
    preimages[str(path)]={'git_blob':got,'sha256':hashlib.sha256(b).hexdigest()}
    return b.decode()
def once(s,a,b):
    assert s.count(a)==1,(s.count(a),a[:150])
    return s.replace(a,b,1)
def edit(s,a,b,start,end=None):
    i=s.index(start);j=s.index(end,i) if end is not None else len(s)
    return s[:i]+once(s[i:j],a,b)+s[j:]
def diff(path,old,new):
    return ''.join(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile='a/'+path,tofile='b/'+path))
def output(name,patch,files):
    (OUT/name).write_text(patch)
    return {p:hashlib.sha256(s.encode()).hexdigest() for p,s in files.items()}
pat='src/sema/check/pattern.rs'; expr='src/sema/check/expr.rs'; stmt='src/sema/check/stmt.rs'
p=read(XSH,pat,'1c46c7321f1f55831b9022f3c331d468e881162a')
e=read(XSH,expr,'54fc327a42ad65ff42a94da5981f0b354f9bb087')
s=read(XSH,stmt,'3607c904deaf70884ef94c1ef72cbe6f85c6f866')
read(XSH,'src/sema/check/decl.rs','c42099e6450b2b14cfa845b6c2ec831fd5ce86b8')
read(XSH,'docs/SPEC.md','87451d5087f31484f99752149397312b863c1f1e')
helper='''    /// Closed error domain known before any match pattern contributes
    /// constraints. Do not infer a new domain from the arms.
    pub(super) fn closed_result_error_family(&self, value_ty: &Type) -> Option<Name> {
        let Type::Result(_, error) = value_ty else { return None };
        let Type::ErrorFamily(family) = error.as_ref() else { return None };
        if value_ty.contains_recovery() || value_ty.contains_inference() {
            return None;
        }
        // Type::ErrorFamily already contains the checked identity. An
        // alias colliding with that identity could have overwritten its
        // metadata, so refuse this extension rather than resolve it twice.
        let family = *family;
        if self.canonical_error_family(family) != family {
            return None;
        }
        // A shadowed Result constructor must not count as an Ok/Err proof.
        for name in [Name::intern("Ok"), Name::intern("Err")] {
            if self.tag_variants.contains_key(&name)
                || self.type_defs.contains_key(&name)
                || self.error_facets.contains(&name)
                || self.error_families.contains_key(&name)
            {
                return None;
            }
        }
        self.error_families.get(&family)
            .filter(|info| !info.variants.is_empty())
            .map(|_| family)
    }

    // A field binding or wildcard cannot fail. Do not extend the proof to
    // tuple/record shapes, literals, dynamic/validated tests or other
    // partial payload matching.
    fn closed_error_field_is_total(&self, arena: &ArenaProgram, pattern: PatternId) -> bool {
        match arena.arena.pattern(pattern).kind {
            ArenaPatternKind::Wildcard => true,
            ArenaPatternKind::Binding(name) => !self.tag_variants.contains_key(&name)
                && !name.as_str().starts_with(|first: char| first.is_ascii_uppercase()),
            ArenaPatternKind::Group(child) | ArenaPatternKind::Alias { pattern: child, .. } =>
                self.closed_error_field_is_total(arena, child),
            ArenaPatternKind::Alternation(items) => arena.arena.pattern_ids(items)
                .any(|child| self.closed_error_field_is_total(arena, child)),
            _ => false,
        }
    }

    /// Extra sufficient coverage for an already checked value match on
    /// Result[T, F], where F is a visible, closed nominal error family.
    /// This deliberately does not change the generic exhaustiveness
    /// predicate used by statements and inference. A caller passes only
    /// unguarded arms after successful ordinary checking.
    pub(super) fn missing_closed_error_result_variants(
        &self,
        arena: &ArenaProgram,
        value_ty: &Type,
        original_family: Option<Name>,
        patterns: &[(PatternId, Span)],
    ) -> Option<Vec<String>> {
        let family = original_family?;
        if self.closed_result_error_family(value_ty) != Some(family) {
            return None;
        }
        let info = self.error_families.get(&family)?;
        let facts = self.exhaustiveness_facts();
        let mut ordinary = super::stmt::VariantCoverage::default();
        let mut pending: Vec<_> = patterns.iter().map(|(pattern, _)| *pattern).collect();
        for (pattern, _) in patterns {
            super::stmt::collect_variant_coverage(arena, *pattern, &facts, &mut ordinary);
        }
        if ordinary.catch_all || ordinary.constructors.contains(&Name::intern("Err")) {
            // The old proof already accounts for the entire Err domain.
            return None;
        }
        let mut payloads = Vec::new();
        while let Some(pattern) = pending.pop() {
            match arena.arena.pattern(pattern).kind {
                ArenaPatternKind::Group(child) | ArenaPatternKind::Alias { pattern: child, .. } =>
                    pending.push(child),
                ArenaPatternKind::Alternation(items) => pending.extend(arena.arena.pattern_ids(items)),
                ArenaPatternKind::Constructor { name, arg: Some(arg) } if name == "Err" =>
                    payloads.push(arg),
                _ => {}
            }
        }

        let facet_key = |name: Name| {
            let spelling = name.as_str();
            spelling.rsplit_once('.').map_or(name, |(_, member)| Name::intern(member))
        };
        let mut covered = FxHashSet::default();
        let mut recognized = false;
        while let Some(pattern) = payloads.pop() {
            let kind = &arena.arena.pattern(pattern).kind;
            match *kind {
                ArenaPatternKind::Group(child) | ArenaPatternKind::Alias { pattern: child, .. } => {
                    payloads.push(child);
                    continue;
                }
                ArenaPatternKind::Alternation(items) => {
                    payloads.extend(arena.arena.pattern_ids(items));
                    continue;
                }
                _ => {}
            }
            // For named variants, the checker's narrowing helper resolves
            // explicit family qualifiers and target-typed variant metadata.
            // A type test's checked type carries the same nominal identity.
            let tested = match kind {
                ArenaPatternKind::Type { .. } | ArenaPatternKind::TestName { .. } =>
                    self.pattern_test_types.get(&pattern).cloned(),
                ArenaPatternKind::ErrorVariant { .. } | ArenaPatternKind::Facet(_) =>
                    self.pattern_test_narrowed_type(arena, pattern),
                _ => None,
            };
            match tested {
                Some(Type::ErrorVariant { family: selected, variant })
                    if selected == family =>
                {
                    let Some(declared) = info.variants.get(&variant) else { continue };
                    recognized = true;
                    let total = if let ArenaPatternKind::ErrorVariant { fields, .. } = *kind {
                        let mut names = FxHashSet::default();
                        arena.arena.pattern_fields(fields).iter().all(|field| {
                            names.insert(field.name)
                                && declared.fields.get(&field.name).is_some()
                                && self.closed_error_field_is_total(arena, field.pattern)
                        })
                    } else {
                        // The checked variant type test has no payload refinements.
                        true
                    };
                    if total { covered.insert(variant); }
                }
                Some(Type::ErrorFamily(selected))
                    if selected == family =>
                {
                    recognized = true;
                    covered.extend(info.variants.keys().copied());
                }
                Some(Type::Error) => {
                    recognized = true;
                    covered.extend(info.variants.keys().copied());
                }
                Some(Type::ErrorFacet(facet)) => {
                    recognized = true;
                    // Use the same declared, guaranteed facet identity as
                    // the existing single-family coverage rule.
                    let facet = facet_key(facet);
                    covered.extend(info.variants.iter()
                        .filter(|(_, variant)| variant.facets.iter()
                            .any(|declared| facet_key(*declared) == facet))
                        .map(|(name, _)| *name));
                }
                _ => {}
            }
        }
        if !recognized {
            return None;
        }
        let mut missing = Vec::new();
        if !ordinary.constructors.contains(&Name::intern("Ok")) {
            missing.push("Ok".to_owned());
        }
        missing.extend(info.variants.keys().filter(|variant| !covered.contains(*variant))
            .map(|variant| format!("Err({family}.{variant})")));
        Some(missing)
    }

    pub(super) fn report_closed_error_result_missing(&mut self, missing: &[String], span: Span) {
        self.error_with_note(
            span,
            &format!("value-producing match must be exhaustive: missing variant(s) `{}`", missing.join(", ")),
            DiagnosticCode::CheckMatchValueExhaustive,
            "handle the missing Ok or error variant using its in-scope family name, or add a deliberate residual arm",
        );
    }

'''
p2=once(p,'    /// A value-producing `match` has no value for an uncovered case, so the\n',helper+'    /// A value-producing `match` has no value for an uncovered case, so the\n')
# Only two scoped routes; source checking, generic proof, and all earlier routes untouched.
e2=edit(e,'        let value_ty = self.check_expr_arena(arena, source, value, None);','''        let match_diagnostics_start = self.diagnostics.len();
        let value_ty = self.check_expr_arena(arena, source, value, None);
        let original_family = self.closed_result_error_family(&value_ty);''','    pub(super) fn check_match_expr_arena(','    fn check_unary_arena(')
e2=edit(e2,'''        let exhaustive = super::stmt::patterns_are_exhaustive_arena(
            arena,
            &value_ty,
            unguarded.iter().map(|(pattern, _)| *pattern),
            &self.exhaustiveness_facts(),
        );
''','''        let ordinary_exhaustive = super::stmt::patterns_are_exhaustive_arena(
            arena,
            &value_ty,
            unguarded.iter().map(|(pattern, _)| *pattern),
            &self.exhaustiveness_facts(),
        );
        let closed_missing = if !ordinary_exhaustive
            && original_family.is_some()
            && !self.diagnostics[match_diagnostics_start..].iter()
                .any(|diagnostic| diagnostic.severity == crate::diagnostic::Severity::Error)
        {
            self.missing_closed_error_result_variants(arena, &value_ty, original_family, &unguarded)
        } else { None };
        let exhaustive = ordinary_exhaustive || closed_missing.as_ref().is_some_and(Vec::is_empty);
''','    pub(super) fn check_match_expr_arena(','    fn check_unary_arena(')
e2=edit(e2,'''            self.report_value_match_not_exhaustive(arena, &value_ty, &unguarded, span);
''','''            if let Some(missing) = closed_missing {
                self.report_closed_error_result_missing(&missing, span);
            } else {
                self.report_value_match_not_exhaustive(arena, &value_ty, &unguarded, span);
            }
''','    pub(super) fn check_match_expr_arena(','    fn check_unary_arena(')
s2=edit(s,'        let value_ty = self.check_expr_arena(arena, source, value, None);','''        let match_diagnostics_start = self.diagnostics.len();
        let value_ty = self.check_expr_arena(arena, source, value, None);
        let original_family = self.closed_result_error_family(&value_ty);''','    fn check_tail_match_arena(','    /// Whether a match scrutinee')
s2=edit(s2,'''        let match_is_exhaustive = match_is_exhaustive_arena(arena, &value_ty, arm_list, &self.exhaustiveness_facts());
''','''        let ordinary_exhaustive = match_is_exhaustive_arena(arena, &value_ty, arm_list, &self.exhaustiveness_facts());
        let completes_without_value = purpose == TailCheckingPurpose::ProcCompletion
            && expectation.is_none()
            && inferred.as_ref().is_none_or(|ty| matches!(ty, Type::Unit | Type::Unknown));
        let closed_missing = if !completes_without_value && !ordinary_exhaustive
            && original_family.is_some()
            && !self.diagnostics[match_diagnostics_start..].iter()
                .any(|diagnostic| diagnostic.severity == crate::diagnostic::Severity::Error)
        {
            let unguarded = arm_list
                .iter()
                .filter(|arm| arm.guard.is_none())
                .map(|arm| (arm.pattern, arena.arena.span(arm.span)))
                .collect::<Vec<_>>();
            self.missing_closed_error_result_variants(arena, &value_ty, original_family, &unguarded)
        } else { None };
        let match_is_exhaustive = ordinary_exhaustive || closed_missing.as_ref().is_some_and(Vec::is_empty);
''','    fn check_tail_match_arena(','    /// Whether a match scrutinee')
s2=edit(s2,'''        if !match_is_exhaustive_arena(arena, &value_ty, arm_list, &self.exhaustiveness_facts())
            && !self.match_scrutinee_definitely_exits_arena(arena, value)
        {
            let unguarded = arm_list
                .iter()
                .filter(|arm| arm.guard.is_none())
                .map(|arm| (arm.pattern, arena.arena.span(arm.span)))
                .collect::<Vec<_>>();
            let completes_without_value = purpose == TailCheckingPurpose::ProcCompletion
                && expectation.is_none()
                && inferred.as_ref().is_none_or(|ty| matches!(ty, Type::Unit | Type::Unknown));
            if completes_without_value {
                self.check_tag_exhaustiveness_arena(arena, &value_ty, unguarded, value_span);
            } else {
                self.report_value_match_not_exhaustive(arena, &value_ty, &unguarded, value_span);
            }
        }
''','''        if !match_is_exhaustive_arena(arena, &value_ty, arm_list, &self.exhaustiveness_facts())
            && !closed_missing.as_ref().is_some_and(Vec::is_empty)
            && !self.match_scrutinee_definitely_exits_arena(arena, value)
        {
            let unguarded = arm_list
                .iter()
                .filter(|arm| arm.guard.is_none())
                .map(|arm| (arm.pattern, arena.arena.span(arm.span)))
                .collect::<Vec<_>>();
            if completes_without_value {
                self.check_tag_exhaustiveness_arena(arena, &value_ty, unguarded, value_span);
            } else if let Some(missing) = closed_missing {
                self.report_closed_error_result_missing(&missing, value_span);
            } else {
                self.report_value_match_not_exhaustive(arena, &value_ty, &unguarded, value_span);
            }
        }
''','    fn check_tail_match_arena(','    /// Whether a match scrutinee')
post={}
post['source.patch']=output('source.patch',diff(pat,p,p2)+diff(expr,e,e2)+diff(stmt,s,s2),{pat:p2,expr:e2,stmt:s2})
# Independent guide correction as two sequential exact diffs. The existing
# broad error advice remains, and the candidate-specific form is conditional.
def guide_variants(g):
    g1=once(g,'''An `Err(e)` arm binds `e` as `Error`, never as the
family: a helper takes `e: Error` and matches inside
(`match e { FetchError.Busy {..} => ..., else => ... }`).''',
    '''An `Err(e)` arm binds the Result's declared failure type.
For a closed family, match all its variants inside that arm; for broad
`Error`, retain a residual arm.''')
    g2=once(g1,'''End such a match with
`else =>` or `Err(e) =>`: a failure that no arm covers stops the script.''',
    '''A value match on a Result with a known closed error family is exhaustive when unguarded arms cover
Ok and every error variant; otherwise use a residual `else =>` or
`Err(e) =>`. A failure no arm covers stops the script.''')
    g2=once(g2,'''For a closed family, match all its variants inside that arm; for broad
`Error`, retain a residual arm.''','''For broad `Error`, retain a residual arm; guarded or partial variant
patterns do not establish full coverage.''')
    return g1,g2
guides={}
corr=''
exp=''
for path,blob in (
    ('docs/templates/agent-context.md','5cfe2ac67d3f588acadcc248584da38b3a21225b'),
    ('docs/agent-context.md','d1cfffbb73e1e5343802a0fd806732868613efc8'),
):
    g=read(XSH,path,blob)
    g1,g2=guide_variants(g)
    corr+=diff(path,g,g1)
    exp+=diff(path,g1,g2)
    guides[path]=(g1,g2)
post['guide-correction.patch']=output('guide-correction.patch',corr,{p:v[0] for p,v in guides.items()})
post['guide-experiment-after-correction.patch']=output('guide-experiment-after-correction.patch',exp,{p:v[1] for p,v in guides.items()})
# Three exact already-selected source-only caller rewrites; no product edits.
sql_files={}
sql_diff=''
for path,blob,old,replacement in [
('src/cli/main.xsh','a693f3660df68b5e01952d4536b7f06a4499a130',
'''    Err(failed) => match failed {
      engine.StatementFailure.Failed {connection: next, cause: cause} => HandleOutcome(handle: Memory(next), lines: [columns_line([]), error_line(cause)], failed: true)
    },
''',
'''    Err(engine.StatementFailure.Failed {connection: next, cause: cause}) => HandleOutcome(handle: Memory(next), lines: [columns_line([]), error_line(cause)], failed: true),
'''),
('src/api/engine.xsh','09bf84e25a289a832688910b4e8e57627dc5dd40',
'''    Err(failed) => match failed {
      StatementFailure.Failed {connection: _, cause: cause} => Err(cause)
    }
''',
'''    Err(StatementFailure.Failed {connection: _, cause: cause}) => Err(cause)
'''),
('src/api/file.xsh','9d17faddf69961c74f76952e458ae308c794bf10',
'''    Err(failed) => match failed {
      engine.StatementFailure.Failed {connection: next, cause} => fail_call(database, next, cause)
    },
''',
'''    Err(engine.StatementFailure.Failed {connection: next, cause}) => fail_call(database, next, cause),
''')]:
    old_source=read(SQL,path,blob)
    if path=='src/api/file.xsh':
        new_source=edit(old_source,old,replacement,'proc local_pragma_statement(', '\nproc ')
        # The next proc search above must begin AFTER the selected proc start;
        # edit locates literal next delimiter from its start, not the preceding newline.
    else:new_source=once(old_source,old,replacement)
    sql_diff+=diff(path,old_source,new_source)
    sql_files[path]=new_source
post['xsqlite-three-callsites.patch']=output('xsqlite-three-callsites.patch',sql_diff,sql_files)
(OUT/'source-identities.json').write_text(json.dumps({'preimages':preimages,'postimage_sha256':post},indent=2,sort_keys=True)+'\n')
