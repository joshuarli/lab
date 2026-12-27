import json,pathlib
a=json.loads(pathlib.Path('cases.json').read_text())
for c in a:c['data']=[list(bytes.fromhex(x)) for x in c['data']]
pathlib.Path('input.json').write_text(json.dumps([{k:v for k,v in c.items() if k!='expected'} for c in a],separators=(',',':'))+'\n')
