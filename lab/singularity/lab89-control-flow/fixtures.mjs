import {createHash} from 'node:crypto';
const fixtures=[];
const add=(id,kind,body)=>{const source=body.trim()+'\nprint main()\n';fixtures.push({id,kind,source,sha256:createHash('sha256').update(source).digest('hex')});};
const main=(id,kind,ret,body)=>add(id,kind,'pure main() -> '+ret+' {\n'+body+'\n}');
add('euclid','success',`pure gcd(a: Int, b: Int) -> Int {
  var x = a
  var y = b
  while y != 0 {
    let r = x % y
    x = y
    y = r
  }
  x
}
pure main() -> Int { gcd(1071, 462) }`);
add('euclid-zero','success',`pure gcd(a: Int, b: Int) -> Int {
  var x = a
  var y = b
  while y != 0 {
    let r = x % y
    x = y
    y = r
  }
  x
}
pure main() -> Int { gcd(24, 0) }`);
add('sum-conditional','success',`pure tally(n: Int) -> Int {
  var i = 0
  var total = 0
  while i < n {
    if i % 2 == 0 { total += i } else { total += 1 }
    i += 1
  }
  total
}
pure main() -> Int { tally(8) }`);
main('nested-loops','success','Int',`  var i = 0
  var count = 0
  while i < 3 {
    var j = 0
    while j < 4 {
      j += 1
      count += 1
    }
    i += 1
  }
  count`);
main('zero-loop','success','Int',`  var value = 17
  while false { value = 1 }
  value`);
main('no-else','success','Int',`  var value = 17
  if true { value += 2 }
  if false { value = 1 }
  value`);
main('nested-branch','success','Int',`  var value = 1
  if true {
    if false { value = 2 } else { value = 3 }
  } else { value = 4 }
  value`);
main('shadow-branch','success','Int',`  var value = 4
  var total = 0
  if true {
    var value = 10
    value += 1
    total += value
  }
  total + value`);
main('shadow-init','success','Int',`  let value = 6
  var total = 0
  if true {
    let value = value + 1
    total = value
  }
  total + value`);
main('loop-shadow','success','Int',`  var value = 2
  var i = 0
  var total = 0
  while i < 3 {
    var value = i + 10
    value += 1
    total += value
    i += 1
  }
  total + value`);
main('same-name-arms','success','Int',`  var total = 0
  if false {
    let step = 2
    total = step
  } else {
    let step = 9
    total = step
  }
  total`);
add('early-branch','success',`pure choose(flag: Bool) -> Int {
  if flag { return 8 }
  return 19
}
pure main() -> Int { choose(true) + choose(false) }`);
add('both-arms-return','success',`pure choose(flag: Bool) -> Int {
  if flag { return 11 } else { return 7 }
}
pure main() -> Int { choose(true) - choose(false) }`);
main('early-loop','success','Int',`  var i = 0
  while i < 5 {
    if i == 3 { return i }
    i += 1
  }
  return -1`);
main('return-from-body','success','Int',`  while true { return 42 }
  return 0`);
add('condition-call','success',`pure small(x: Int) -> Bool { x < 5 }
pure main() -> Int {
  var i = 0
  while small(i) { i += 1 }
  i
}`);
add('dead-overflow','success',`pure over(x: Int) -> Int { x + 1 }
pure main() -> Int {
  if false { return over(9223372036854775807) }
  6
}`);
add('dead-loop-error','success',`pure divide(x: Int) -> Int { 7 / x }
pure main() -> Int {
  while false { return divide(0) }
  3
}`);
add('branch-chosen-error','runtime',`pure over(x: Int) -> Int { x + 1 }
pure main() -> Int {
  if true { return over(9223372036854775807) } else { return 4 }
}`);
add('condition-first-error','runtime',`pure divide(z: Int) -> Int { 7 / z }
pure over(x: Int) -> Int { x + 1 }
pure main() -> Int {
  while divide(0) > 1 { return over(9223372036854775807) }
  1
}`);
add('loop-body-first-error','runtime',`pure divide(z: Int) -> Int { 7 / z }
pure over(x: Int) -> Int { x + 1 }
pure main() -> Int {
  var i = 0
  while i < 2 {
    let bad = over(9223372036854775807)
    i = bad + divide(0)
  }
  i
}`);
add('later-loop-failure','runtime',`pure divide(z: Int) -> Int { 7 / z }
pure main() -> Int {
  var i = 0
  var total = 0
  while i < 3 {
    total += divide(2 - i)
    i += 1
  }
  total
}`);
main('wrong-if-type','static-refuse','Int',`  if 1 { return 1 }
  return 2`);
main('wrong-while-type','static-refuse','Int',`  while 1 { return 1 }
  return 2`);
main('leaked-local','static-refuse','Int',`  if true { let hidden = 1 }
  hidden`);
main('immutable-shadow','static-refuse','Int',`  var value = 4
  if true {
    let value = 9
    value += 1
  }
  value`);
main('dead-unknown','static-refuse','Int',`  if false { return unknown }
  3`);
main('wrong-nested-return','static-refuse','Int',`  if true { return false }
  7`);
add('malformed-else','static-refuse',`pure main() -> Int {
  if true { return 1 } else return 2
}`);
main('value-if','scope-refuse','Int','  if true { 1 } else { 2 }');
main('break-scope','scope-refuse','Int',`  var i = 0
  while i < 5 { i += 1; break }
  i`);
main('continue-scope','scope-refuse','Int',`  var i = 0
  while i < 5 { i += 1; continue }
  i`);
main('else-if-scope','scope-refuse','Int',`  if false { return 1 } else if true { return 2 }
  return 3`);
add('budget-loop','budget',`pure long(n: Int) -> Int {
  var i = 0
  while i < n { i += 1 }
  i
}
pure main() -> Int { long(1000) }`);
add('budget-across-calls','budget',`pure count(n: Int) -> Int {
  var i = 0
  while i < n { i += 1 }
  i
}
pure main() -> Int { count(300) + count(300) }`);
console.log(JSON.stringify(fixtures,null,2));
