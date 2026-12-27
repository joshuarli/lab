# Finite transformation-specific model; no production IR or theorem claim.
# Distinct predicates and concrete reference/candidate evaluators.
type MotionFacts = {total: Bool, stable: Bool, write: Bool, unknown: Bool, observed: Bool}
type ReuseFacts = {same_operands: Bool, dominates: Bool, killed: Bool, region_changed: Bool, observed: Bool}
type Observation = {value: Int, state: Int, fault: Str, trace: List[Str]}

pure permit_motion(f: MotionFacts) -> Bool {
  f.total and f.stable and !f.write and !f.unknown and !f.observed
}
pure permit_reuse(f: ReuseFacts) -> Bool {
  f.same_operands and f.dominates and !f.killed and !f.region_changed and !f.observed
}

pure motion_reference(length: Int, count: Int, write: Bool, unknown: Bool, observed: Bool) -> Observation {
  var state = length
  var result = 0
  var trace: List[Str] = []
  for i in range(0, count) {
    if observed { trace += ["read"] }
    result += state
    trace += ["checkpoint"]
    if write { state += 1; trace += ["write"] }
    if unknown { state += 2; trace += ["unknown"] }
  }
  Observation(value: result, state: state, fault: "", trace:)
}
pure motion_hoisted(length: Int, count: Int, write: Bool, unknown: Bool, observed: Bool) -> Observation {
  let cached = length
  var state = length
  var result = 0
  var trace: List[Str] = []
  if observed { trace += ["read"] }
  for i in range(0, count) {
    result += cached
    trace += ["checkpoint"]
    if write { state += 1; trace += ["write"] }
    if unknown { state += 2; trace += ["unknown"] }
  }
  Observation(value: result, state: state, fault: "", trace:)
}

pure division_fault(a: Int, b: Int) -> Str {
  return "division-by-zero" when b == 0
  return "overflow" when a == (-9223372036854775807 - 1) and b == -1
  ""
}
pure reuse_reference(a: Int, b: Int, same: Bool, dominates: Bool, killed: Bool, region_changed: Bool, observed: Bool) -> Observation {
  var trace: List[Str] = []
  if dominates {
    if observed { trace += ["first"] }
    let first_fault = division_fault(a, b)
    return Observation(value: 0, state: b, fault: "first:" + first_fault, trace:) when first_fault != ""
    let first = a / b
    # First successful result is consumed independently.
    trace += [f"first-result:${first}"]
  }
  trace += ["checkpoint"]
  if region_changed { trace += ["handler-transition"] }
  let rhs = if !same or killed { 1 } else { b }
  if killed { trace += ["unknown"] }
  if observed { trace += ["second"] }
  let second_fault = division_fault(a, rhs)
  return Observation(value: 0, state: rhs, fault: "second:" + second_fault, trace:) when second_fault != ""
  Observation(value: a / rhs, state: rhs, fault: "", trace:)
}
pure reuse_cached(a: Int, b: Int, same: Bool, dominates: Bool, killed: Bool, region_changed: Bool, observed: Bool) -> Observation {
  var trace: List[Str] = []
  # Naive cached candidate assumes evaluation is already dominated.
  if observed { trace += ["first"] }
  let fault = division_fault(a, b)
  return Observation(value: 0, state: b, fault: "first:" + fault, trace:) when fault != ""
  let cached = a / b
  if dominates { trace += [f"first-result:${cached}"] }
  trace += ["checkpoint"]
  if region_changed { trace += ["handler-transition"] }
  if killed { trace += ["unknown"] }
  let rhs = if !same or killed { 1 } else { b }
  Observation(value: cached, state: rhs, fault: "", trace:)
}

var motion_allowed = 0
var motion_refused = 0
var motion_naive_divergent = 0
for length in [0, 1, 3] {
  for count in [0, 1, 3] {
    for write in [false, true] {
      for unknown in [false, true] {
        for observed in [false, true] {
          let facts = MotionFacts(total: true, stable: true, write:, unknown:, observed:)
          let expected = motion_reference(length, count, write, unknown, observed)
          let attempted = motion_hoisted(length, count, write, unknown, observed)
          if permit_motion(facts) {
            assert !write and !unknown and !observed
            assert expected == attempted
            motion_allowed += 1
          } else {
            assert write or unknown or observed
            motion_refused += 1
            if expected != attempted { motion_naive_divergent += 1 }
          }
        }
      }
    }
  }
}
# Explicitly planted non-total and unknown-identity examples.
assert !permit_motion(MotionFacts(total: false, stable: true, write: false, unknown: false, observed: false))
assert !permit_motion(MotionFacts(total: true, stable: false, write: false, unknown: false, observed: false))

var reuse_allowed = 0
var reuse_refused = 0
var reuse_naive_divergent = 0
let domain = [(-9223372036854775807 - 1), -1, 0, 1, 9223372036854775807]
for a in domain {
  for b in domain {
    for same in [false, true] {
      for dominates in [false, true] {
        for killed in [false, true] {
          for region_changed in [false, true] {
            for observed in [false, true] {
              let facts = ReuseFacts(same_operands: same, dominates:, killed:, region_changed:, observed:)
              let expected = reuse_reference(a, b, same, dominates, killed, region_changed, observed)
              let attempted = reuse_cached(a, b, same, dominates, killed, region_changed, observed)
              if permit_reuse(facts) {
                assert same and dominates and !killed and !region_changed and !observed
                assert expected == attempted
                reuse_allowed += 1
              } else {
                assert !same or !dominates or killed or region_changed or observed
                reuse_refused += 1
                if expected != attempted { reuse_naive_divergent += 1 }
              }
            }
          }
        }
      }
    }
  }
}
assert motion_allowed == 9
assert motion_refused == 63
assert reuse_allowed == 25
assert reuse_refused == 775
print "motion accepted ${motion_allowed}; refused ${motion_refused}; naive divergences ${motion_naive_divergent}; planted type/totality refusals 2"
print "reuse accepted ${reuse_allowed}; refused ${reuse_refused}; naive divergences ${reuse_naive_divergent}"
