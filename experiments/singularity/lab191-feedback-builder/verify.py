import json
from pathlib import Path
rows=json.loads(Path('manifest.json').read_text())['rows']
output={}
for mode in ('default','forced'):
 for arm in ('baseline','treatment'):
  lines=Path(f'{arm}-{mode}.out').read_text().splitlines()
  assert len(lines)==len(rows)
  assert not Path(f'{arm}-{mode}.err').read_bytes()
  output[(arm,mode)]=lines
  for r,s in zip(rows,lines,strict=True):
   assert s.startswith(r['name']+'|')
   if r['expected_hex'] is not None:
    assert s==r['name']+'|ok|'+r['expected_hex'],r['name']
   elif r['name'] != 'cap-reject':
    assert s.startswith(r['name']+'|malformed|'+r['name']+'|'),r['name']
for mode in ('default','forced'):
 assert output[('baseline',mode)][:-1]==output[('treatment',mode)][:-1]
 assert output[('baseline',mode)][-1]=='cap-reject|malformed|cap-reject|cap-reject: malformed: a compressed section is shorter than it says'
 assert output[('treatment',mode)][-1]=='cap-reject|limit|research-cap|research cap exceeded'
for arm in ('baseline','treatment'): assert output[(arm,'default')]==output[(arm,'forced')]
expected='cleanup 000000\nsuccess 414100\ncleanup 000000\nfailure owned: malformed: early failure\n'
for mode in ('default','forced'):
 assert Path(f'alias-{mode}.out').read_text()==expected
 for arm in ('baseline','treatment'):
  assert '7 passed; 0 failed; 0 skipped' in Path(f'donor-{arm}-{mode}.out').read_text()
  assert not Path(f'donor-{arm}-{mode}.err').read_bytes()
print('13 success rows with exact Python oracle ×4, 173 source malformed controls ×4, 186 pair equality ×2, 187 mode agreement ×2, 1 cap distinct ×2; alias/cleanup and 28 native donor tests passed')
