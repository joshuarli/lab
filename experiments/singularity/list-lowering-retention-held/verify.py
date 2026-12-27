"""Metadata-only evidence verification. Never extracts or executes archive content."""
from pathlib import Path, PurePosixPath
import hashlib
import json
import tarfile

P = Path(__file__).resolve().parent
H = lambda b: hashlib.sha256(b).hexdigest()
assert H((P/'source.tar.gz').read_bytes()) == '1bed7261bd213c46a81cfbd18e86d870b4533430e2e44a65cabd34ff0aa1b500'
assert H((P/'receipts.tar.gz').read_bytes()) == 'e935f346e40d702238661e3a6244256fcf2ca287c6b56b0b9f1a92588466886e'

def archive(name, count):
    with tarfile.open(P/name, 'r:gz') as t:
        out = {}
        for m in t:
            n = PurePosixPath(m.name)
            assert m.isfile() and not n.is_absolute() and '..' not in n.parts
            assert m.name == str(n) and m.name not in out and m.size <= 2*1024**2
            out[m.name] = t.extractfile(m).read()
        assert len(out) == count
    return out

def manifest(b):
    rows = {}
    for row in b.decode().splitlines():
        h, n = row.split('  ', 1)
        assert n not in rows
        rows[n] = h
    return rows

s = archive('source.tar.gz', 42)
r = archive('receipts.tar.gz', 26)
for name in ('PREREG.sha256', 'INCUMBENT.sha256', 'CANDIDATE.sha256', 'CONTROLLER.sha256'):
    for n, h in manifest(s[name]).items():
        assert H(s[n]) == h
a = {n[2:]: b for n,b in s.items() if n.startswith('A/')}
c = {n[2:]: b for n,b in s.items() if n.startswith('C/')}
assert len(a) == len(c) == 16 and a.keys() == c.keys()
assert {n for n in a if a[n] != c[n]} == {'pipeline.xsh'}
assert H(a['pipeline.xsh']) == 'c01c6b426fe5d06a73f9708109a7bbed513f28f24d8db5bcb7fa36da3b990017'
assert H(c['pipeline.xsh']) == '7c4b3e1d91c3a897426dad0cc6272ac8f26d061d0fe1fedea61f9fc5cdd30a7d'

assert H(r['FILES.sha256']) == 'ecaac0c3e784cbf39c705a54e6d478df84a649fdcc96680acb750ce00ca1a1a8'
assert H(r['summary.json']) == '551ead8d4cdf41828761b2b750111fcdd40ac07c68715132264035abb044037e'
normal = json.loads((P/'NORMALIZATION.json').read_bytes())['normalized_files']
expected = {n.removeprefix('./'): h for n,h in manifest(r['FILES.sha256']).items()}
assert len(expected) == 25 and expected.keys() == r.keys()-{'FILES.sha256'}
assert len(normal) == 8
for n,h in expected.items():
    if n in normal:
        row = normal[n]
        assert row['original_sha256'] == h and row['normalized_sha256'] == H(r[n])
        assert row['replacements'] == r[n].count(b'${WORKSPACE}/') == 4
        assert n.endswith('.receipt.json')
    else:
        assert H(r[n]) == h

receipts = {}
for n in normal:
    d = json.loads(r[n])
    name = n.removesuffix('.receipt.json')
    assert d['status'] == 0 and d['timedout'] is False
    assert H(r[name+'.stdout']) == d['stdout_sha256']
    assert H(r[name+'.stderr']) == d['stderr_sha256']
    assert d['host_steal_pct'] <= 5
    receipts[name] = d
    if name.startswith('check.'):
        assert r[name+'.stdout'] == b'' and r[name+'.stderr'].startswith(b'xsht check:')
assert len([n for n in receipts if n.startswith('check.')]) == 4
files = []
for arm in ('A1','B1','B2','A2'):
    n = 'A-C.' + arm
    d = json.loads(r[n+'.stdout'])
    assert r[n+'.stderr'] == b'' and d['tracking_active'] is True
    assert d['roots'] == ['measure.xsh'] and len(d['files']) == 1
    f = d['files'][0]
    assert f['path'] == 'measure.xsh' and f['source_bytes'] == 656 and f['diagnostics'] == 0
    assert f['lowered_constructed_functions'] == f['lowered_function_count'] == f['function_body_check_entries'] == 152
    assert f['lowered_blocker_events'] == 0 and not f['lowered_retained_estimated']
    files.append(f)
assert [f['ast_expr_count'] for f in files] == [17673,17667,17667,17673]
tables = [{x['name']: x['retained_bytes'] for x in f['ast_tables']} for f in files]
assert len(tables[0]) == 68 and all(t == tables[0] for t in tables)
assert [tables[0][k] for k in ['expr_tags','expr_data','expr_spans']] == [35328,282624,282624]
for key, av, cv in [('ast_retained_bytes',1431856,1431856),('semantic_retained_bytes',9791907,9771523),('lowered_retained_bytes',2543594,2314032),('retained_after_drop_bytes',5381063,5151188)]:
    assert [f[key] for f in files] == [av,cv,cv,av]
for name,av,cv in [('lower',27449318,27445269),('after_drop',11747780,11517793)]:
    assert [next(x for x in f['stages'] if x['name']==name)['peak_bytes'] for f in files] == [av,cv,cv,av]
summary = json.loads(r['summary.json'])
assert summary['metrics']['process_cpu_seconds']['qualified'] is False
assert summary['metrics']['process_wall_ns']['qualified'] is False
assert summary['metrics']['process_max_rss_kib']['qualified'] is True
assert [receipts['A-C.'+a]['max_rss_kib'] for a in ('A1','B1','B2','A2')] == [64728,64796,64984,64728]
print('PASS: exact frozen source and raw receipt identities; 4+4 actual successful commands; 68 capacities unchanged')
print('HOLD: expression count 17673 -> 17667 exceeds frozen 17663 target; no further gates')
