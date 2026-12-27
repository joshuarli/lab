use shield
let raw: Any = {encoded: "<x>"}
print (shield.render(raw.require(shield.Hidden)?))
