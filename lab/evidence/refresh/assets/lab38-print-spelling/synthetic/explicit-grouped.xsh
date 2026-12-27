let n = 42
let row = {name: "a b", size: 3}
let values = [10, 20]
let path = p"a/../b"
proc mark(value: Int) -> Int {
  print f"mark {value}"
  return value
}
print (n) (row.name) (row.size) (values[1]) (path)
print ("plain") ("") (7) (true)
print (f"pad={n:04d}")
print (mark(1)) (mark(2))
print ("skipped") when false
eprint (row.name) (n)
print --flush (n)
print ("--flush")
print ("finished")
