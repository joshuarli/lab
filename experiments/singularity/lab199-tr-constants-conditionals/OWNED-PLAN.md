# Stage3 owned check-only controls

Mutate only actual source-generated ordinary Stage3 Programs from initial
qualified smoke. No provided or malformed Program execution. Positive checks
for constant read/permuted repeated read/local shadow, lazy conditional,
terminal chain and exact subtract. Negative one-edit controls: constant
literal record-build wrong schema/field permutation/operand type, wrong
record field projection, noncanonical unused metadata, Bool condition
transfer mismatch, invalid branch target, wrong branch stack type/join,
malformed terminal chain return, wrong return signature, strict unused
metadata. Retain verify_program versus certificate-authentication difference
where unused operands are intentionally rejected only by strict shape.
Independent actual typed/CFG/init audit on ordinary admitted Programs,
constant inlining with no new op/global slot, lexical local shadow, selected
lazy branches and same typed stack joins, terminal chain exact Bool control.
No new runtime/authority claim. Fixture frozen before any check invocation.
