"""Independent expected-source/format check. Never called by generator."""
from pathlib import Path
import hashlib,json,re,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
SOURCE=ROOT/'xsh-current/core/lib/system_report.xsh'
EXPECTED=HERE/'expected-six.xsh'
def verify_expected():
    source=SOURCE.read_bytes()
    assert SHA(source)=='6bb8f3339e8855392dc77778d7b98793112bfb3f419a4f34949bbaef9b700414'
    lines=source.splitlines(keepends=True)
    cases=json.loads((HERE/'slices.json').read_bytes())
    originals=[]
    for row in cases:
        b=b''.join(lines[row['first']-1:row['last']])
        assert SHA(b)==row['sha256'] and len(b)==row['bytes']
        assert b.startswith(b'pure '+row['name'].encode()+b'(')
        originals.append(b)
    assert sum(len(x) for x in originals)==2313
    expected=b'\n'.join(originals)
    assert expected==EXPECTED.read_bytes()
    assert (HERE/'wrong-order.xsh').read_bytes()!=expected
    assert (HERE/'wrong-mapper.xsh').read_bytes()!=expected
    return source,cases,originals,expected
def compare(candidate):
    source,cases,originals,expected=verify_expected()
    b=Path(candidate).read_bytes()
    if b!=expected:return False
    # Independently verify exact full original context reconstruction from emitted
    # six functions; never use this as emission input. Every nonselected byte kept.
    emitted=list(re.finditer(rb'^pure [a-z_]+\([^\n]+\) -> [^\n]+ \{\n.*?^}\n',b,re.M|re.S))
    assert len(emitted)==len(cases)
    lines=source.splitlines(keepends=True)
    parts=[];at=0
    for entry,m,old in zip(cases,emitted,originals):
        assert m.group()==old and SHA(m.group())==entry['sha256']
        parts.extend(lines[at:entry['first']-1]);parts.append(m.group());at=entry['last']
    parts.extend(lines[at:])
    assert b''.join(parts)==source
    return True
if __name__=='__main__':
    assert len(sys.argv)==2
    raise SystemExit(0 if compare(sys.argv[1]) else 1)
