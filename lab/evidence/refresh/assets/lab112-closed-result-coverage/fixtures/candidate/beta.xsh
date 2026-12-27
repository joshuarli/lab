##! Owned nominal collision test module.

## Distinct failure family.
export error Fault = Shared(detail: Str) | Busy : Timeout
