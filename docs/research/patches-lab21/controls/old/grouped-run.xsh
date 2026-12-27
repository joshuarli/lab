proc choose(c: Bool) [process] -> Status? {
  return (run.status /bin/true) when c
  null
}
let a = choose(true)
let b = choose(false)
print (a != null)
print (b == null)
