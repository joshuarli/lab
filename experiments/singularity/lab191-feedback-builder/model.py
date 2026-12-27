"""Abstract private-prefix model; not emitted IR or an authenticated verifier."""
from itertools import product

def list_reference(actions, cap):
    a=[]
    for i,act in enumerate(actions):
        if act[0]=='push':
            _,v=act
            if not 0<=v<=255: return i,'byte',bytes(a)
            if len(a)+1>cap: return i,'cap',bytes(a)
            a+=[v]
        else:
            _,d,n=act
            if not 1<=d<=32768 or d>len(a): return i,'distance',bytes(a)
            if not 3<=n<=258: return i,'length',bytes(a)
            if len(a)+n>cap: return i,'cap',bytes(a)
            for _ in range(n): a.append(a[len(a)-d])
    return len(actions),'ok',bytes(a)

def byte_model(actions, cap, frozen_prefix=False):
    b=bytearray()
    for i,act in enumerate(actions):
        if act[0]=='push':
            v=act[1]
            if v<0 or v>255: return i,'byte',bytes(b)
            if len(b)==cap: return i,'cap',bytes(b)
            b.append(v)
        else:
            _,d,n=act
            if d<1 or d>32768 or d>len(b): return i,'distance',bytes(b)
            if n<3 or n>258: return i,'length',bytes(b)
            if n>cap-len(b): return i,'cap',bytes(b)
            snapshot=bytes(b[-d:]) if frozen_prefix else None
            for j in range(n):
                if snapshot is not None:
                    # Deliberately incorrect single frozen interval (no evolving prefix).
                    if j>=len(snapshot): return i,'frozen-prefix',bytes(b)
                    b.append(snapshot[j])
                else: b.append(b[-d])
    return len(actions),'ok',bytes(b)

A=[('push',v) for v in (-1,0,255,256)]+[('copy',d,n) for d in (0,1,2,3,32769) for n in (2,3,4,259)]
rows=0
for cap in (0,1,4,8):
 for length in range(4):
  for actions in product(A,repeat=length):
   assert list_reference(actions,cap)==byte_model(actions,cap)
   rows+=1
# Finite positive long-distance boundary at the model level only.
actions=tuple(('push',v%256) for v in range(32768))+(('copy',32768,258),)
assert list_reference(actions,65536)==byte_model(actions,65536)
assert list_reference((('push',65),('copy',1,3)),8)!=byte_model((('push',65),('copy',1,3)),8,True)
# Explicit shape checks for the model eligibility predicate, not runtime facts.
NEEDED={'private','fresh','exact_byte_domain','ordered_prefix','exact_index','known_source','append_len_read_final_only'}
def eligible(facts):
    return type(facts) is dict and set(facts)==NEEDED and all(facts[k] is True for k in NEEDED)
known={k:True for k in NEEDED}
assert eligible(known)
for key in NEEDED:
    assert not eligible({**known,key:False})
for foreign in ('alias','escape','defer_capture','unknown_call','rebind','foreign_fact'):
    assert not eligible({**known,foreign:True})
assert not eligible({'malformed':None}) and not eligible(None)
print(f'{rows} exhaustive finite action/cap rows, 1 maximum distance positive, 1 frozen-prefix mutant rejected, 15 eligibility refusals')
