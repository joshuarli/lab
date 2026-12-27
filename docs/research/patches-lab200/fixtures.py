"""Frozen fictional three-package resolver input domain. No external queries."""
import json
from pathlib import Path

def edge(target,lo,hi,optional=False):return dict(target=target,lo=lo,hi=hi,optional=optional)
def entry(pkg,v,deps=()):return dict(pkg=pkg,v=v,deps=list(deps))
def problem(id,entries,lo=1,hi=2):return dict(id=id,rootLo=lo,rootHi=hi,entries=entries)
rows=[]
a_b=[[],[edge('B',2,2)],[edge('B',1,1)],[edge('B',2,2,True)]]
a_c=[[],[edge('C',1,1)],[edge('C',2,2,True)]]
b_c=[[edge('C',2,2)],[edge('C',1,1,True)],[edge('C',1,1)]]
# Availability masks remove exact catalog rows. Candidate domains stay fixed.
missing=[set(),{('B',2)},{('C',1)},{('B',1),('C',2)}]
root_bounds=[(1,2),(2,2),(1,1)]
for i,ab in enumerate(a_b):
 for j,ac in enumerate(a_c):
  for k,bc in enumerate(b_c):
   for m,removed in enumerate(missing):
    for p,(lo,hi) in enumerate(root_bounds):
     entries=[entry('A',2,ab+ac),entry('A',1,[edge('B',1,1,True),edge('C',1,1)]),entry('B',2,bc),entry('B',1,[edge('C',2,2,True)]),entry('C',2),entry('C',1)]
     entries=[e for e in entries if (e['pkg'],e['v']) not in removed]
     # Permute catalog declaration order without changing fixed search order.
     if (i+j+k+m+p)%2:entries.reverse()
     rows.append(problem(f'matrix-{i}-{j}-{k}-{m}-{p}',entries,lo,hi))
# Directed special controls: absent optional, absent required, repeated conflicting
# dependency order, no root, first conflict preserved, malformed ordering.
A=lambda deps:entry('A',2,deps)
B=lambda deps:entry('B',2,deps)
C2=entry('C',2); C1=entry('C',1)
special=[
 problem('all-child-absent-optional',[A([edge('B',2,2,True),edge('C',2,2,True)])],2,2),
 problem('all-child-absent-required',[A([edge('B',1,2),edge('C',1,2,True)])],2,2),
 problem('two-level-backtrack',[A([edge('B',1,2),edge('C',1,1)]),B([edge('C',2,2)]),entry('B',1,[edge('C',1,1)]),C2,C1],2,2),
 problem('root-backtrack',[A([edge('B',2,2)]),entry('A',1,[edge('B',1,1)]),entry('B',1),C1]),
 problem('ordered-range-priority',[A([edge('B',1,1),edge('B',2,2)]),B([]),entry('B',1),C2],2,2),
 problem('reversed-range-priority',[A([edge('B',2,2),edge('B',1,1)]),B([]),entry('B',1),C2],2,2),
 problem('optional-before-required',[A([edge('B',2,2,True),edge('B',1,1)]),entry('B',1),C1],2,2),
 problem('parent-constraint-order',[A([edge('B',2,2),edge('C',1,1)]),B([edge('C',2,2)]),C2,C1],2,2),
 problem('no-root',[B([]),C1]),
 problem('first-root-conflict-kept',[entry('A',2),entry('A',1,[edge('B',2,2)])],1,1),
 problem('root-bad-range-and-duplicate',[A([]),A([])],0,2),
 problem('root-reversed-range',[A([])],2,1),
 problem('bad-package',[entry('Z',2),A([])]),
 problem('bad-version',[entry('A',0),A([])]),
 problem('duplicate-version',[A([]),A([edge('B',1,1)])]),
 problem('backward-edge',[A([]),B([edge('A',1,2)])]),
 problem('unknown-edge',[A([edge('Z',1,2)])]),
 problem('invalid-edge-range',[A([edge('B',2,1)])]),
 problem('invalid-edge-priority',[A([edge('B',0,2),edge('Z',1,1)])]),
 problem('duplicate-before-bad-edge',[A([edge('Z',1,1)]),A([])]),
]
rows.extend(special)
assert len(rows)==432+20 and len({q['id'] for q in rows})==len(rows)
Path('fixtures.json').write_text(json.dumps(rows,ensure_ascii=True,separators=(',',':'))+'\n')
