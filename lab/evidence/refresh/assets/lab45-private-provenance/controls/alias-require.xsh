use aliasbox
let raw: Any = {encoded: "<x>"}
let forged = raw.require(aliasbox.Exposed)?
print (aliasbox.render(forged))
