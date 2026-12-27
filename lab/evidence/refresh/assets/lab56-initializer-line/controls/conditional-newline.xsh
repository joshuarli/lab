var seen = 0
let enabled = true
let verdict =
  if enabled {
  seen += 1
  "yes"
} else {
  seen += 2
  "no"
}
print $verdict $seen
