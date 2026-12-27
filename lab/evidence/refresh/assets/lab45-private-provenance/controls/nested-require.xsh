use aliasbox
let raw: Any = {value: {encoded: "<x>"}}
let forged = raw.require(aliasbox.Box)?
print (aliasbox.render_box(forged))
