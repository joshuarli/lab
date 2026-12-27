import hashlib
import json
from pathlib import Path
rows=json.loads(Path('supplement-manifest.json').read_text())['rows']
expected=[r['expected_line'] for r in rows]
for arm in ('baseline','treatment'):
 for mode in ('default','forced'):
  stdout=Path(f'supplement-{arm}-{mode}.out')
  stderr=Path(f'supplement-{arm}-{mode}.err')
  assert not stderr.read_bytes()
  assert stdout.read_text().splitlines()==expected, (arm,mode)
print('4 exact rows × 4 source/mode arms, no unexpected stderr')
for r in rows:
 state={k:r[k] for k in ('name','size','bytes','input_sha256','expected_data_sha256')}
 if r['expected_data_sha256'] is None: state['expected_line']=r['expected_line']
 else: state['kind']='ok'
 print(json.dumps(state,separators=(',',':')))
