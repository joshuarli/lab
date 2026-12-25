##! Logical grouped-query attention fixture indices.
## Return the KV head per query head or [-1] for an invalid grouping.
export pure heads(queries: Int, kv: Int) -> List[Int] {
  if queries <= 0 or kv <= 0 or queries % kv != 0 {
    return [-1]
  }
  let group = queries / kv
  [i / group for i in range(queries)]
}
