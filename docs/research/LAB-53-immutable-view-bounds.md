# LAB-53: Verify immutable byte-view row bounds relationally
Status: in progress
Priority: P0
Effort: S

LAB42 established a real XLD guarded header-reader improvement. LAB51 rejected
additional symbol/relocation source rewrites because the actual direct reads
already use optional native scalar read functions. This study asks whether a
single sound local compiler certificate could prove the bounds of fixed-width
row reads in both shapes without source rewrites. No compiler build or product
change; no claim of speed or accepted implementation.

- Audit current exact producer evidence, range and Bytes lowering/verification.
- Independently model exact-view length, positive fixed stride, quotient,
  half-open loop item, field offset and supported read width using finite
  arbitrary-precision adversarial enumeration; prove signed representability.
- Separately check actual published XSH bounded loop, malformed row, empty,
  stale sliced view, equal-length shifted slice, invalid read widths/offsets,
  negative range, signedness, overflow and outer cleanup in ordinary and
  forced-frame modes. Preserve actual observer evidence, not measured speed.
- Reject if certificate is redundant, admits invalid fields or suppresses
  checked error, first fault, evaluation, observer/poll/defer effects.
- Refine only if a narrow owner-bound authenticated witness can be verified
  by existing producer machinery. Missing modulo guard is not inherently
  unsafe for complete rows but must retain malformed-input behavior. No
  unchecked pointers, wide language proof framework or compiler prototype.

See [registration](../../lab/evidence/refresh/2026-12-27-lab53-immutable-view-bounds.md).
