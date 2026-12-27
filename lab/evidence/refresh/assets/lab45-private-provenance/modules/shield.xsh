##! Deliberately private nominal identity for a synthetic escaped text value.
nominal type Hidden = {encoded: Str}

pure escape(raw: Str) -> Str {
  raw.replace("&", with: "&amp;").replace("<", with: "&lt;").replace(">", with: "&gt;").replace("\"", with: "&quot;").replace("'", with: "&#x27;")
}

## Construct by applying the contextual encoder.
export pure make(raw: Str) -> Hidden {
  Hidden(encoded: escape(raw))
}

## Serialize the private nominal type, relying on its claimed provenance.
export pure render(value: Hidden) -> Str {
  f"<span>{value.encoded}</span>"
}

## Safer boundary: consume raw text and escape within the serializer.
export pure render_raw(raw: Str) -> Str {
  f"<span>{escape(raw)}</span>"
}
