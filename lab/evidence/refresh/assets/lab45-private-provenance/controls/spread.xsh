use shield
let token = shield.make("x")
let copied = {...token, encoded: "<x>"}
print (shield.render(copied))
