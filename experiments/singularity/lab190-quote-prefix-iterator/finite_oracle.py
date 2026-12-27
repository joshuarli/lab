"""Finite byte-class oracle; no compiler or lexer execution."""
from itertools import product
PREFIXES=(b"rx",b"fp",b"b",b"p",b"g",b"e",b"f",b"r",b"")
CLASSES=(34,114,120,102,112,98,103,101,0)
def incumbent(s):
    return any(s.startswith(prefix+b'"') for prefix in PREFIXES)
def discriminant(s):
    a=s[0]
    if a==34:return True
    b=s[1] if len(s)>1 else -1
    if a in (98,112,103,101,102,114) and b==34:return True
    c=s[2] if len(s)>2 else -1
    return (a==114 and b==120 and c==34) or (a==102 and b==112 and c==34)
if __name__=="__main__":
    seen=0
    for n in (1,2,3):
        for row in product(CLASSES,repeat=n):
            s=bytes(row)
            assert incumbent(s)==discriminant(s),row
            seen+=1
    assert seen==819
    print({"finite_byte_class_cases":seen,"mismatch":0})
