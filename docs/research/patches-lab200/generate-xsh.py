"""Insert only independently frozen fictional literals into the checked template."""
import json,pathlib
P=pathlib.Path
rows=json.loads(P('fixtures.json').read_text());template=P('resolver.xsh.in').read_text()+P('report.xsh.in').read_text()
def lit(x):
 if isinstance(x,str):return json.dumps(x)
 if isinstance(x,bool):return str(x).lower()
 if isinstance(x,int):return str(x)
 if isinstance(x,list):return '['+','.join(map(lit,x))+']'
 if isinstance(x,dict):return '{'+','.join(k+':'+lit(v) for k,v in x.items())+'}'
 raise AssertionError(x)
assert template.count('__FIXTURES__')==1
P('compare.xsh').write_text(template.replace('__FIXTURES__',lit(rows)))
