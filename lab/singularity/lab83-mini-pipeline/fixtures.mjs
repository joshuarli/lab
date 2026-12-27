// Independently authored fixtures, no historical source corpus.
import {createHash} from 'node:crypto';
const fixtures=[];
const add=(id,kind,body)=>{const source=body.trim()+'\nprint main()\n';fixtures.push({id,kind,source,sha256:createHash('sha256').update(source).digest('hex')});};
const main=(id,kind,ret,body)=>add(id,kind,'pure main() -> '+ret+' {\n'+body+'\n}');
add('locals-call','success',`pure increment(x: Int) -> Int { x + 1 }
pure scale(x: Int, factor: Int) -> Int { x * factor }
pure main() -> Int {
  let seed = increment(4)
  var total = scale(seed, 3)
  total += 2
  total = total - 1
  return increment(total)
}`);
add('argument-order','success',`pure difference(a: Int, b: Int) -> Int { a - b }
pure main() -> Int { difference(30, 7) }`);
add('nested-calls','success',`pure triple(x: Int) -> Int { x * 3 }
pure difference(a: Int, b: Int) -> Int { a - b }
pure main() -> Int { difference(triple(9), triple(2)) }`);
main('local-store','success','Int',`  var value = 24
  value -= 3
  value *= 2
  value /= 5
  value %= 3
  value`);
main('precedence','success','Int','  3 + 4 * 5 - 2');
main('left-associative','success','Int','  31 - 7 - 4');
main('negative-div','success','Int','  -17 / 5');
main('negative-rem','success','Int','  -17 % 5');
main('negative-divisor','success','Int','  17 % -5');
main('maximum','success','Int','  9223372036854775806 + 1');
main('minimum','success','Int','  0 - 9223372036854775807 - 1');
main('safe-neg','success','Int','  -9223372036854775807');
add('bool-call','success',`pure lower(a: Int, b: Int) -> Bool { a < b }
pure invert(flag: Bool) -> Bool { !flag }
pure main() -> Bool { invert(lower(9, 2)) }`);
main('bool-equality','success','Bool','  true != false');
main('int-equality','success','Bool','  7 == 7');
main('bool-store','success','Bool',`  var flag = true
  flag = false
  !flag`);
add('lazy-and','success',`pure divide(z: Int) -> Int { 1 / z }
pure main() -> Bool { false and (divide(0) == 0) }`);
add('lazy-or','success',`pure divide(z: Int) -> Int { 1 / z }
pure main() -> Bool { true or (divide(0) == 0) }`);
main('bool-and','success','Bool','  true and false');
main('bool-or','success','Bool','  false or true');
add('add-overflow','runtime',`pure sum(a: Int, b: Int) -> Int { a + b }
pure main() -> Int { sum(9223372036854775807, 1) }`);
add('sub-overflow','runtime',`pure sub(a: Int, b: Int) -> Int { a - b }
pure main() -> Int { sub(0 - 9223372036854775807 - 1, 1) }`);
add('mul-overflow','runtime',`pure mul(a: Int, b: Int) -> Int { a * b }
pure main() -> Int { mul(9223372036854775807, 2) }`);
add('mul-negative-overflow','runtime',`pure mul(a: Int, b: Int) -> Int { a * b }
pure main() -> Int { mul(0 - 9223372036854775807 - 1, -1) }`);
add('neg-overflow','runtime',`pure negate(a: Int) -> Int { -a }
pure main() -> Int { negate(0 - 9223372036854775807 - 1) }`);
add('div-overflow','runtime',`pure divide(a: Int, b: Int) -> Int { a / b }
pure main() -> Int { divide(0 - 9223372036854775807 - 1, -1) }`);
add('rem-overflow','runtime',`pure remain(a: Int, b: Int) -> Int { a % b }
pure main() -> Int { remain(0 - 9223372036854775807 - 1, -1) }`);
add('divide-zero','runtime',`pure divide(a: Int, b: Int) -> Int { a / b }
pure main() -> Int { divide(7, 0) }`);
add('remain-zero','runtime',`pure remain(a: Int, b: Int) -> Int { a % b }
pure main() -> Int { remain(7, 0) }`);
const errors=`pure over(x: Int) -> Int { x + 1 }
pure divide(z: Int) -> Int { 7 / z }
`;
add('first-error-binary-left','runtime',errors+'pure main() -> Int { over(9223372036854775807) + divide(0) }');
add('first-error-binary-right','runtime',errors+'pure main() -> Int { divide(0) + over(9223372036854775807) }');
add('first-error-call-left','runtime',errors+`pure combine(a: Int, b: Int) -> Int { a + b }
pure main() -> Int { combine(over(9223372036854775807), divide(0)) }`);
add('first-error-call-right','runtime',errors+`pure combine(a: Int, b: Int) -> Int { a + b }
pure main() -> Int { combine(divide(0), over(9223372036854775807)) }`);
add('selected-and-right','runtime',`pure divide(z: Int) -> Int { 7 / z }
pure main() -> Bool { true and (divide(0) == 0) }`);
add('selected-or-right','runtime',`pure divide(z: Int) -> Int { 7 / z }
pure main() -> Bool { false or (divide(0) == 0) }`);
main('unknown-local','static-refuse','Int','  not_bound + 1');
main('unknown-in-lazy','static-refuse','Bool','  false and unknown_flag');
main('unknown-call','static-refuse','Int','  no_such(2)');
add('wrong-arity','static-refuse',`pure twice(x: Int) -> Int { x * 2 }
pure main() -> Int { twice() }`);
add('wrong-type','static-refuse',`pure twice(x: Int) -> Int { x * 2 }
pure main() -> Int { twice(true) }`);
main('immutable-store','static-refuse','Int',`  let a = 3
  a = 4
  a`);
main('return-type','static-refuse','Int','  true');
main('duplicate-local','scope-refuse','Int',`  let x = 3
  let x = 4
  x`);
add('forward-call','scope-refuse',`pure call_later(x: Int) -> Int { later(x) }
pure later(x: Int) -> Int { x + 1 }
pure main() -> Int { call_later(3) }`);
add('unsupported-type','scope-refuse',`pure identity(x: Str) -> Str { x }
pure main() -> Int { 1 }`);
main('unsupported-list','scope-refuse','Int','  [1, 2].len()');
main('unsupported-if','scope-refuse','Int','  if true { 1 } else { 2 }');
console.log(JSON.stringify(fixtures,null,2));
