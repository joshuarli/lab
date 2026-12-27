pure shown(path: RelPath) -> Str { path.display() }
proc invoke(handle: Pure, argument: Any) -> Result[Str] {
  handle.call(argument).require(Str)
}
print (invoke(shown, p"../x")?)
