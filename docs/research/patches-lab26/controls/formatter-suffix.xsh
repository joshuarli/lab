proc forms() {
  let a = [@(__marker_x).entries, @(__marker_y)()]
  consume(@(__marker_z).items)
  let b = collect { yield @(__marker_w).entries }
  run @(__marker_cmd).tail
  run @(__marker_arg) --x
  run @g"*.txt"
}
