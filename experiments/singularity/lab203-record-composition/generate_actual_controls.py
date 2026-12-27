#!/usr/bin/env python3
"""Prospective ordinary XSH checker/runtime controls, all owned source."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent/'actual-controls'
rows=[]
def case(name,source,check,stdout=None,status=0,stderr=''):
    p=ROOT/(name+'.xsh');p.write_text(source.strip()+'\n');rows.append(dict(id=name,file=p.name,check=check,stdout=stdout,status=status,stderr=stderr))
case('literal-disjoint', '''
let result = {...{a: 1}, ...{b: 2}}
print result.a + result.b
''',['check.spread-hides-field'])
case('literal-overlap-final-type', '''
let result = {...{a: 1}, ...{a: "after"}}
let text: Str = result.a
print $text
''',[], 'after\n')
case('literal-overlap-same-type', '''
let result = {...{a: 1}, ...{a: 2}}
print result.a
''',[], '2\n')
case('width-hidden', '''
type Base = {name: Str}
type Wide = {name: Str, TERM: Str}
pure overlay(r: Base) -> Int {
  let m = {TERM: 1, ...r}
  m.TERM + 1
}
let wide: Wide = {name: "n", TERM: "s"}
print (overlay(wide))
''',['check.spread-hides-field'])
case('branch-hidden', '''
pure join(flag: Bool, term: Str) -> Int {
  let r = if flag { {} } else { {TERM: term} }
  let m = {TERM: 1, ...r}
  m.TERM + 1
}
print (join(false, "s"))
''',['check.spread-hides-field'])
case('later-spread-hidden', '''
type Base = {name: Str}
type Seeded = {x: Int}
type Wide = {name: Str, x: Str}
pure merge(seed: Seeded, r: Base) -> Int {
  let m = {...seed, ...r}
  m.x + 1
}
let wide: Wide = {name: "n", x: "s"}
print (merge({x: 1}, wide))
''',['check.spread-hides-field'])
case('named-later-safe', '''
type Base = {name: Str}
type Wide = {name: Str, TERM: Str}
pure after(r: Base) -> Int {
  let m = {...r, TERM: 1}
  m.TERM + 1
}
let wide: Wide = {name: "n", TERM: "s"}
print (after(wide))
''',[], '2\n')
case('one-row-inferred-rest', '''
pure with_state(row) { {...row, state: "staged-only"} }
let first = with_state({source_revision: "rev", attempts: 3})
let second = with_state({archive_bytes: 7, valid: true, state: "old"})
print first.source_revision
print first.attempts
print second.archive_bytes
print second.valid
print second.state
''',[], 'rev\n3\n7\ntrue\nstaged-only\n')
case('two-independent-generic', '''
pure compose(left, right) { {...left, ...right} }
let result = compose({source_revision: "r"}, {archive_bytes: 5})
print result.source_revision
print result.archive_bytes
''',['check.spread-not-record','check.spread-hides-field'])
case('tool-cache-one-sided-pin', '''
type Pin = {name: Str, size: Int, sha256: Str}
type Identity = {tool: Str, name: Str, size: Int, sha256: Str}
let selected: Pin = {name: "archive", size: 3, sha256: "abc"}
let identity = Identity(tool: "kache-engine", ...selected)
print identity.tool
print identity.name
print identity.size
print identity.sha256
''',[], 'kache-engine\narchive\n3\nabc\n')
case('effects-right-wins', '''
proc mark(n: Int) [io] -> Int { print $n; n }
let result = {a: mark(1), ...{a: mark(2)}}
print result.a
''',[], '1\n2\n2\n')
case('effects-failure', '''
proc first() [io, error] -> Result[Int, Error] { print "first"; fail "first-failure" }
proc later() [io] -> Int { print "later"; 2 }
let result = {a: first()?, ...{a: later()}}
print result.a
''',[], 'first\n',3,'first-failure')
case('null-present-override', '''
type Base = {a: Str?}
let base: Base = {a: null}
let result = {...base, ...{a: "after"}}
print result.a
''',[], 'after\n')
(ROOT/'cases.json').write_text(json.dumps(rows,indent=2)+'\n')
print(len(rows), sum(not x['check'] for x in rows), sum(bool(x['check']) for x in rows))
