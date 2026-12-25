##! Causal positions.
## Return the visible half-open interval.
export pure visible(position: Int, window: Int) -> List[Int] {
  if position < 0 or window < 0 { return [-1] }
  let end = position + 1
  if window == 0 or window >= end { return [0, end] }
  [end - window, end]
}
