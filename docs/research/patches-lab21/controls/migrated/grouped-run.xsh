proc choose(c: Bool) [process] -> Status? {
  if c { return (run.status /bin/true) }
  null
}

let a = choose(true)
let b = choose(false)
print (a != null)
print (b == null)
