# Baseline probes for dense Bool scalar lists (XSH-725 proposal): today a
# List[Bool] element is a 32-byte LoweredValue where a dense bitmap would be 1
# bit per element. Modes: 0 build a List[Bool] comprehension, 1 iterate it, 2
# build rows of List[Bool] (rows x 40), 3 build and index a per-symbol
# redirect-like list (marked / unmarked), 4 Int comprehension control (dense
# since XSH #1693), 5 Bool literal list at the same size as mode 0.
proc main() [env, error, io] {
  let size = env.int("XSH_DENSE_BOOL_SIZE", 1000)?
  let mode = env.int("XSH_DENSE_BOOL_MODE", 0)?
  if mode == 0 {
    let xs = [index % 3 == 0 for index in range(size)]
    print f"{xs.len()}"
  } else if mode == 1 {
    let xs = [index % 3 == 0 for index in range(size)]
    var count = 0
    for value in xs { if value { count += 1 } }
    print f"{count}"
  } else if mode == 2 {
    let width = 40
    let rows: List[List[Bool]] = [[(row + column) % 3 == 0 for column in range(width)] for row in range(size)]
    print f"{rows.len() * width}"
  } else if mode == 3 {
    let redirect = [index % 7 == 0 for index in range(size)]
    var marked = 0
    for index in range(size) { if redirect[index] { marked += 1 } }
    print f"{marked}"
  } else if mode == 4 {
    let xs = [index % 3 for index in range(size)]
    print f"{xs.len()}"
  } else if mode == 5 {
    let xs: List[Bool] = [true, false, false, true, false, false, true, false, false, true, false, false, true, false, false, true, false, false, true, false, false, true, false, false, true, false, false, true, false, false, true, false]
    print f"{xs.len()}"
  }
}
main()
