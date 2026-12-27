## Prepared constant nominal tag admission. No dynamic payload support.
use tag_alpha
use tag_beta
enum Wire: Str { WireReady = "ready-v1", WireHeld = "held-v1" }
enum Payload { Item(Int) }
type Tagged = {state: tag_alpha.Alpha, extra: Int}
type Narrow = {state: tag_alpha.Alpha}
const ALPHA_READY: tag_alpha.Alpha = tag_alpha.Ready
const ALPHA_HELD: tag_alpha.Alpha = tag_alpha.Held
const BETA_READY: tag_beta.Beta = tag_beta.Ready
const WIRE_READY: Wire = .WireReady
const STATES: List[tag_alpha.Alpha] = [ALPHA_READY, ALPHA_HELD]
const TAGGED: Tagged = Tagged(state: ALPHA_READY, extra: 41)
const PAYLOAD_ITEM: Payload = .Item(7)

pure prepared_alpha() -> tag_alpha.Alpha { ALPHA_READY }
pure prepared_beta() -> tag_beta.Beta { BETA_READY }
pure prepared_wire() -> Wire { WIRE_READY }
pure prepared_compare(state: tag_alpha.Alpha) -> Bool { state == ALPHA_READY }
pure prepared_choice(state: Bool) -> tag_alpha.Alpha { if state { ALPHA_READY } else { ALPHA_HELD } }
pure prepared_match() -> Int { match ALPHA_READY { tag_alpha.Ready => 1, tag_alpha.Held => 2 } }
pure prepared_after_increment(number: Int) -> tag_alpha.Alpha { if number + 1 > 0 { ALPHA_READY } else { ALPHA_HELD } }
pure prepared_default(state: tag_alpha.Alpha = ALPHA_HELD) -> tag_alpha.Alpha { state }
pure prepared_list(index: Int) -> tag_alpha.Alpha { STATES[index] }
pure prepared_record() -> Tagged { TAGGED }
pure prepared_payload() -> Payload { PAYLOAD_ITEM }
pure dynamic_payload(number: Int) -> Payload { .Item(number) }

if args.len() > 0 and args[0] == "overflow" {
  let result = prepared_after_increment(9223372036854775807)
  assert result == tag_alpha.Ready
  exit 0
}

let alpha = prepared_alpha()
let beta = prepared_beta()
let a: Any = alpha
let b: Any = beta
assert alpha == tag_alpha.Ready and beta == tag_beta.Ready
assert a != b
assert a.require(tag_alpha.Alpha)? == alpha
assert a.require(tag_beta.Beta) is Err(_)
assert b.require(tag_alpha.Alpha) is Err(_)
assert prepared_compare(tag_alpha.Ready)
assert !prepared_compare(tag_alpha.Held)
assert prepared_choice(true) == tag_alpha.Ready and prepared_choice(false) == tag_alpha.Held
assert prepared_match() == 1
assert prepared_after_increment(0) == tag_alpha.Ready and prepared_after_increment(-2) == tag_alpha.Held
assert prepared_default() == tag_alpha.Held
assert prepared_default(tag_alpha.Ready) == tag_alpha.Ready
assert prepared_list(0) == tag_alpha.Ready and prepared_list(1) == tag_alpha.Held
assert json.encode(prepared_wire())? == "\"ready-v1\""
let tagged = prepared_record()
assert tagged.state == tag_alpha.Ready and tagged.extra == 41
let narrow: Narrow = tagged
let opaque: Any = narrow
assert opaque.require(Tagged)? == tagged
assert opaque.require_exact(Narrow) is Err(_)
assert opaque.require_stripped(Narrow)? == Narrow(state: tag_alpha.Ready)
assert prepared_payload() == .Item(7)
assert dynamic_payload(11) == .Item(11)
print "constant tag controls ok"
