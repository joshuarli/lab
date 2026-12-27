"""Independent finite-domain semantic model; not the XSH compiler.

Canonical declarations and explicit checked payload; no inference or dynamic cast.
"""
from dataclasses import dataclass
from itertools import combinations, permutations
@dataclass(frozen=True)
class State:
    family: str
    variant: str
    payload: int
    facet: str = ""
OK = State("ok", "", 0)
OPEN = State("foreign", "Shared", 0)
A=(State("alpha/Fault","Shared",0),State("alpha/Fault","Shared",1),
   State("alpha/Fault","Missing",0,"NotFound"))
B=(State("beta/Fault","Shared",0),State("beta/Fault","Shared",1),
   State("beta/Fault","Busy",0,"Timeout"))
REC=(State("local/Local","Record",0),State("local/Local","Record",1),
     State("local/Local","Other",0))
@dataclass(frozen=True)
class Arm:
    label: str
    kind: str
    family: str=""
    variant: str=""
    facet: str=""
    literal: int|None=None
    guard: bool=False
    record: bool=False
    invalid: bool=False
    alias: bool=False
def match(arm,state,guard_value=True,mutant="none"):
    if arm.invalid:return False
    if arm.kind=="ok": return state==OK
    if state==OK:return False
    if arm.guard and not guard_value:return False
    if arm.kind=="all":return True
    if arm.kind=="facet":return state.facet==arm.facet
    return (state.variant==arm.variant and
            (state.family==arm.family or mutant=="bare-name") and
            (arm.literal is None or state.payload==arm.literal))
def decide(domain,arms,mutant="none"):
    # Conservative sufficient coverage: only fully checked, irrefutable arms.
    # Open residual never counted by a finite family or facet set.
    covered=set()
    for arm in arms:
        if arm.invalid or (arm.guard and mutant!="ignore-guard") or ((arm.literal is not None or arm.record) and mutant!="ignore-payload"):
            continue
        for state in domain:
            if mutant=="ignore-payload" and arm.literal is not None:
                if state.family==arm.family and state.variant==arm.variant: covered.add(state)
            elif match(arm,state,True,mutant):
                covered.add(state)
    return covered==set(domain)
O=Arm("ok","ok")
AS=Arm("a-shared","variant","alpha/Fault","Shared")
AM=Arm("a-missing","variant","alpha/Fault","Missing")
BS=Arm("b-shared","variant","beta/Fault","Shared")
BB=Arm("b-busy","variant","beta/Fault","Busy")
FG=Arm("guarded","variant","alpha/Fault","Shared",guard=True)
FL=Arm("literal","variant","alpha/Fault","Shared",literal=1)
NF=Arm("not-found","facet",facet="NotFound")
FF=Arm("fallback","all")
AL=Arm("alias","variant","alpha/Fault","Shared",alias=True)
IR=Arm("invalid","variant","alpha/Fault","Shared",invalid=True)
RR=Arm("record","variant","local/Local","Record",record=True,literal=1)
RW=Arm("record-bind","variant","local/Local","Record")
RO=Arm("other","variant","local/Local","Other")
cases=(( "family-complete",(OK,*A),(O,AS,AM),True),
("family-facet",(OK,*A),(O,AS,NF),True),
("family-guard",(OK,*A),(O,FG,AM),False),
("family-literal",(OK,*A),(O,FL,AM),False),
("family-missing-ok",(OK,*A),(AS,AM),False),
("family-alias",(OK,*A),(O,AL,AM),True),
("family-invalid-field",(OK,*A),(O,IR,AM),False),
("union-complete",(OK,*A,*B),(O,AS,AM,BS,BB),True),
("union-missing-same-named-sibling",(OK,*A,*B),(O,AS,AM,AS,BB),False),
("union-missing-family",(OK,*A,*B),(O,AS,AM),False),
("union-missing-variant",(OK,*A,*B),(O,AS,AM,BS),False),
("open-residual",(OK,*A,*B,OPEN),(O,AS,AM,BS,BB),False),
("open-catchall",(OK,*A,*B,OPEN),(O,AS,AM,BS,BB,FF),True),
("record-partial",(OK,*REC),(O,RR,RO),False),
("record-binding",(OK,*REC),(O,RW,RO),True))
for name,domain,arms,want in cases:
    assert decide(domain,arms)==want,name
    print(f"{name} coverage={str(want).lower()}")
# Independently enumerate finite observed values for arbitrary unguarded/guarded/literal
# subsets on closed + residual domain. Conservative false negatives permitted; false
# positives forbidden. Guards are evaluated in both possible truth valuations.
templates=(O,AS,AM,BS,BB,FG,FL,NF,FF,AL,IR)
n=0
for domain in ((OK,*A),(OK,*A,*B),(OK,*A,*B,OPEN)):
    for size in range(len(templates)+1):
        for arms in combinations(templates,size):
            if decide(domain,arms):
                assert all(any(match(arm,s,g) for arm in arms)
                           for s in domain for g in (False,True))
            n+=1
print(f"subset soundness controls={n}")
# First matching arm, including guard and alias, is unchanged when selecting
# outer Err once and then inner candidates in their original global order.
# This is only the flat-to-nested semantic abstraction, not a source rewrite.
def first(arms,state,g):
    return next((a.label for a in arms if match(a,state,g)),None)
n=0
for arms in permutations((O,FG,AS,AM,BS,BB)):
    for state in (OK,*A,*B):
        for g in (False,True):
            flat=first(arms,state,g)
            nested=first(tuple(a for a in arms if (a.kind=="ok")==(state==OK)),state,g)
            assert nested==flat
            n+=1
print(f"first-arm order controls={n}")
for mutant,case in (("bare-name",cases[8]),("ignore-guard",cases[2]),("ignore-payload",cases[3])):
    name,domain,arms,want=case
    assert not want and decide(domain,arms,mutant)
    print(f"mutant {mutant} rejected by {name}")
