##! Separate experimental module exposing nominal identity through aliases.
nominal type Hidden = {encoded: Str}
## Public name for the private identity.
export type Exposed = Hidden
## Public schema carrying private identity.
export type Box = {value: Hidden}
## Serialize a value of the private identity.
export pure render(value: Hidden) -> Str { f"<span>{value.encoded}</span>" }
## Serialize the nested private identity.
export pure render_box(box: Box) -> Str { render(box.value) }
