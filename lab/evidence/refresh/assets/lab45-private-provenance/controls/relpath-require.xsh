pure shown(path: RelPath) -> Str { path.display() }
let good: Any = p"a/b"
let bad: Any = p"../x"
print (shown(good.require(RelPath)?))
print (bad.require(RelPath) is Err(_))
