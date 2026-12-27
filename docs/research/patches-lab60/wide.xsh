type Token = {value: Int, label: Str}

pure choose(row: Token, cold: Bool, depth: Int) -> Int {
  return choose(row, cold, depth - 1) when depth > 0
  if cold {
    let v0 = row.value
    let v1 = v0 + 1
    let v2 = v1 + 1
    let v3 = v2 + 1
    let v4 = v3 + 1
    let v5 = v4 + 1
    let v6 = v5 + 1
    let v7 = v6 + 1
    let v8 = v7 + 1
    let v9 = v8 + 1
    let v10 = v9 + 1
    let v11 = v10 + 1
    let v12 = v11 + 1
    let v13 = v12 + 1
    let v14 = v13 + 1
    let v15 = v14 + 1
    let v16 = v15 + 1
    let v17 = v16 + 1
    let v18 = v17 + 1
    let v19 = v18 + 1
    let v20 = v19 + 1
    let v21 = v20 + 1
    let v22 = v21 + 1
    let v23 = v22 + 1
    let v24 = v23 + 1
    let v25 = v24 + 1
    let v26 = v25 + 1
    let v27 = v26 + 1
    let v28 = v27 + 1
    let v29 = v28 + 1
    let v30 = v29 + 1
    let v31 = v30 + 1
    let v32 = v31 + 1
    let v33 = v32 + 1
    let v34 = v33 + 1
    let v35 = v34 + 1
    let v36 = v35 + 1
    let v37 = v36 + 1
    let v38 = v37 + 1
    let v39 = v38 + 1
    let v40 = v39 + 1
    let v41 = v40 + 1
    let v42 = v41 + 1
    let v43 = v42 + 1
    let v44 = v43 + 1
    let v45 = v44 + 1
    let v46 = v45 + 1
    let v47 = v46 + 1
    let v48 = v47 + 1
    let v49 = v48 + 1
    let v50 = v49 + 1
    let v51 = v50 + 1
    let v52 = v51 + 1
    let v53 = v52 + 1
    let v54 = v53 + 1
    let v55 = v54 + 1
    let v56 = v55 + 1
    let v57 = v56 + 1
    let v58 = v57 + 1
    let v59 = v58 + 1
    let v60 = v59 + 1
    let v61 = v60 + 1
    let v62 = v61 + 1
    let v63 = v62 + 1
    let v64 = v63 + 1
    return v64
  }
  row.value + 1
}

proc scoped(flag: Bool) {
  var kept = Token(value: 0, label: "outer")
  if flag {
    let owned = Token(value: 1, label: "left")
    defer { print f"defer:{owned.label}" }
    kept = owned
  } else {
    let owned = Token(value: 2, label: "right")
    defer { print f"defer:{owned.label}" }
    kept = owned
  }
  let owned = Token(value: 3, label: "after")
  print f"kept:{kept.label}; after:{owned.label}"
}

let mode = args[0]
let row = Token(value: 1, label: "fixture")
if mode == "hot" {
  let n = args[1].parse_int() ?? 0
  let depth = args[2].parse_int() ?? 0
  assert n > 0 and depth >= 0
  var total = 0
  for _ in range(n) { total += choose(row, false, depth) }
  assert total == n * 2
  print $total
} else if mode == "cold" {
  assert choose(row, true, 2) == 65
  print "cold:65"
} else if mode == "scope" {
  scoped(true)
  scoped(false)
} else if mode == "fault" {
  defer { print "cleanup" }
  print "before"
  let _ = choose(Token(value: 9223372036854775807, label: "overflow"), true, 2)
  print "unreachable"
} else { assert false }
