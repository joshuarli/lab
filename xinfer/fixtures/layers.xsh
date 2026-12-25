##! Per-layer RoPE theta schedule.
## Return theta per layer, zero every full-attention layer, or [-1] for an invalid schedule.
export pure layers(count: Int, period: Int, theta: Int) -> List[Int] {
  if count <= 0 or period <= 0 or theta <= 0 {
    return [-1]
  }
  var values: List[Int] = []
  for i in range(count) {
    if (i + 1) % period == 0 {
      values += [0]
    } else {
      values += [theta]
    }
  }
  values
}
