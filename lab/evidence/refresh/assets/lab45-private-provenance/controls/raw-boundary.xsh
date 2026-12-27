use shield
proc invoke(handle: Pure, argument: Any) -> Result[Str] {
  handle.call(argument).require(Str)
}
print (shield.render_raw("<x>&"))
print (invoke(shield.render_raw, "<x>&")?)
