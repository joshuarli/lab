##! Packed unsigned code group.
## Return the 64 codes or [-1] for an invalid width, length or byte.
export pure unpack(bits: Int, octets: List[Int]) -> List[Int] {
  if bits != 4 and bits != 5 and bits != 6 { return [-1] }
  if octets.len() != 8 * bits { return [-1] }
  let valid = [octet for octet in octets if octet >= 0 and octet <= 255]
  if valid.len() != octets.len() { return [-1] }
  let one = 1
  let mask = (one.word_shl(bits)) - 1
  var codes: List[Int] = []
  for i in range(64) {
    let offset = i * bits
    let index = offset / 8
    let shift = offset % 8
    let low = octets[index]
    let high = if shift + bits <= 8 { 0 } else { octets[index + 1] }
    let code = low.word_shr(shift).word_or(high.word_shl(8 - shift))
    codes += [code.word_and(mask)]
  }
  codes
}
