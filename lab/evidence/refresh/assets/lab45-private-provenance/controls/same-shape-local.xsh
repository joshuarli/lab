use shield
nominal type Hidden = {encoded: Str}
print (shield.render(Hidden(encoded: "<x>")))
