# Conditional guide/spec change (not applied)

Current released guide and SPEC remain unchanged. This wording applies only after owner-approved, separately qualified compiler implementation and independent Full/runtime replay. LAB112's separate existing-guide correction about `Err(e)` binding the declared Result error type, not necessarily broad Error, is prerequisite documentation reconciliation; do not imply its P2 experimental syntax has shipped.

For distinct, visible, nominal error families in an explicitly known `type Failure = Union[A, B]`, match an error **value** directly by qualified variant after the compiler extension:

```xsh
match problem {
  A.Shared {code} => f"a:{code}"
  A.Missing {message} => message
  B.Shared {detail} => detail
  B.Busy => "busy"
}
```

Use the family qualification even when two families share the same variant name. A whole-family type arm still works. An unguarded total payload binding/wildcard covers its declared variant; a literal, partial pattern or guard may fail, so add remaining arms or a deliberate `else =>`. On an open `Error` or non-nominal/mixed union, keep the existing appropriate narrowing/catch-all route. The direct qualified binding form also works in `if let`, where bound fields have the selected variant's types; the original union expression is not automatically narrowed and a failed match does not subtract a variant. `value is A.Shared` and implicit `.Shared` on a union are unchanged and unsupported; do not teach them as equivalent. This is direct ErrorVariant matching, **not** nested `Err(A.Shared)` P2/P4, inference, structural error identity or variant-subtracted returns.

If qualified, update `docs/templates/agent-context.md` Results section and generated `docs/agent-context.md` by the existing docs generator; SPEC §6.8 and 4.12 should explicitly distinguish exact family+variant coverage from ordinary type-test union coverage, and §6.10 should document checked payload-binding conditional with no new narrowing. Add exact snippets through current docs test pipeline. No changes to formal grammar (existing syntax); separate Lean/checker proof update is required if semantic/coverage formal corpus claims are changed. Do not add this to active guide before product qualification.
