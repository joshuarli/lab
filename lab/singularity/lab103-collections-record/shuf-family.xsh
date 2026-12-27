type WideSum = {value: List[Int], overflow: Bool}
pure wide_less(left: List[Int], right: List[Int]) -> Bool {
  for index in range(8) {
    return left[index] < right[index] when left[index] != right[index]
  }

  false
}

pure wide_add(left: List[Int], right: List[Int]) -> WideSum {
  var value = [0, 0, 0, 0, 0, 0, 0, 0]
  var carry = 0

  for offset in range(8) {
    let index = 7 - offset
    let sum = left[index] + right[index] + carry
    value[index] = sum % 256
    carry = sum / 256
  }

  {value: value, overflow: carry != 0}
}

pure wide_subtract(left: List[Int], right: List[Int]) -> List[Int] {
  var value = [0, 0, 0, 0, 0, 0, 0, 0]
  var borrow = 0

  for offset in range(8) {
    let index = 7 - offset
    var difference = left[index] - right[index] - borrow

    if difference < 0 {
      difference += 256
      borrow = 1
    } else {
      borrow = 0
    }

    value[index] = difference
  }

  value
}

pure wide_bit_length(value: List[Int]) -> Int {
  for index in range(8) {
    let byte = value[index]

    if byte != 0 {
      var top = byte
      var byte_bits = 0

      while top > 0 {
        byte_bits += 1
        top = top / 2
      }

      return (7 - index) * 8 + byte_bits
    }
  }

  0
}
