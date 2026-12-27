##! Owned nominal collision test module.

## Distinct failure family.
export error Fault = Shared(code: Int) | Missing(message: Str) : NotFound
