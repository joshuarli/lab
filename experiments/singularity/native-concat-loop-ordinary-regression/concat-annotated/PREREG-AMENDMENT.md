# One prospective harness-only nullable equality annotation

Original witness inputs0fe1cffdc40b65537e9c2f938b868a0cba7101327d6572c8b40fddc436a68b1f,
controller83ab00020b7f5a583a85a074d28ecb9a0d67a7b90e648b8b74ce0943b9a80aed,
raw63f3071519c460b534323dc7db01c90b0ec257066185be7d482c3c73c77531d0.
Original first actual old checker rc2 six type-mismatch diagnostics
solely on unannotated nullable expected equality literals lines28–30;
controller rc1, no runtime or remaining checks. Preserve original
source/raw/evidence unchanged. No reinterpretation of held result.

Coordinator explicitly approved one prospective correction: move the
three exact expected literal operands to local variables declared
List[Int?], then compare against those variables. No case body,
actual concat/mutation, input, expected value or success/fault oracle
change. Original other fixtures, expected stdout, toolchain and
controller exact. New independent source/work/evidence directory.
Run same pinned35 checker, normal/forced and exact fault gates once;
stop on any further refusal/mismatch without retries or edits.
No native toolchain/owner/source/CI/publication.
