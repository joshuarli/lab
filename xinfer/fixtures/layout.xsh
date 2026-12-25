##! Affine group layout.
## Return [packed U32 count, scale count, bias count] or [-1] for an invalid shape.
export pure layout(rows: Int, width: Int, bits: Int) -> List[Int] {
  if rows <= 0 or width <= 0 or width % 64 != 0 or bits < 4 or bits > 6 {
    return [-1]
  }
  let groups = rows * (width / 64)
  [groups * bits * 2, groups, groups]
}
