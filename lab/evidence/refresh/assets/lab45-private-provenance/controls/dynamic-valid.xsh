use shield
proc invoke(handle: Pure, argument: Any) -> Result[Str] {
  handle.call(argument).require(Str)
}
print (invoke(shield.render, {encoded: "<x>"})?)
