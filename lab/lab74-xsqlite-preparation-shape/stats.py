#!/usr/bin/env python3
import json,re,pathlib
from graph import W,SRC,RAW,PIN,X,ENTRIES,sha,manifest,guarded
assert sha(X.read_bytes())=='8502c2acea8e7f5693e133e20ed5ed93f984c4c9473966bc4c968987d0d67bf9'
expected=json.loads((RAW/'sources.json').read_text());assert manifest()==expected
shape=json.loads((RAW/'shape4201.json').read_text())
tops=json.loads((RAW/'top-level-review.json').read_text())
# Source review of exact transitive top-level declaration/const candidates:
# all top-level starts are declarations, closing punctuation, and literal constants.
# No proc/cli main, export let/var, top-level effect statements.
for file,lines in tops.items():
    for _,t in lines:
        assert re.match(r'^(use |export |type |nominal |error |pure |proc |stream |const |enum |[})\]])',t), (file,t)
        assert not re.match(r'^(proc main|cli main|export (?:let|var|const))',t),(file,t)
results={}
for i,entry in enumerate(ENTRIES):
    if not shape[entry]['admitted_by_size']:continue
    assert all(n in tops for n in shape[entry]['source_hashes'])
    rows=[]
    for arm in ['A1','A2']:
        name=f'stats-{i}-{arm}'
        cwd=W/'runs'/name;cwd.mkdir(parents=True)
        file=RAW/name/'stats.json'
        root,rec=guarded('stats-aef',name,[str(X),'runtime-stats','--json',str(file),str(SRC/entry)],cwd,45)
        if rec['status']!=0 or (root/'stdout').read_bytes() or (root/'stderr').read_bytes() or not file.is_file():
            rows.append({'admitted':False,'receipt':rec,'stdout_sha':sha((root/'stdout').read_bytes()),'stderr':(root/'stderr').read_text(errors='replace')})
            print(entry,arm,'REFUSED',rec['status'],(root/'stderr').read_text(errors='replace')[:400],flush=True)
            break
        data=json.loads(file.read_text())
        assert data['tracking_active'] is True and data['status']==0 and data['stdout_bytes']==0 and data['stderr_bytes']==0
        for key in ['construction','execution']:
            assert set(data[key])>={'alloc_bytes','alloc_count','live_bytes','peak_bytes'}
            assert all(isinstance(data[key][k],int) and data[key][k]>=0 for k in ['alloc_bytes','alloc_count','live_bytes','peak_bytes'])
        assert not list(cwd.iterdir()),('unexpected application output',cwd)
        assert manifest()==expected
        row={'admitted':True,'receipt':rec,'construction':data['construction'],'execution':data['execution'],'stats_sha256':sha(file.read_bytes())}
        rows.append(row); print(entry,arm,row['construction'],row['execution'],flush=True)
    pair=len(rows)==2 and all(row['admitted'] for row in rows)
    stable=pair and all(abs(rows[1]['construction'][key]-rows[0]['construction'][key])/max(rows[0]['construction'][key],1)<=.01 for key in ['alloc_count','alloc_bytes'])
    results[entry]={'rows':rows,'stable_pair':stable}
    (RAW/'stats-summary.json').write_text(json.dumps(results,sort_keys=True)+'\n')
assert manifest()==expected
