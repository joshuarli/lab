import json,collections,pathlib
root=pathlib.Path(__file__).resolve().parent
def load(name):return json.loads((root/name).read_text())
def rows(name):return [json.loads(x) for x in (root/name).read_text().splitlines()]
for stem in ('preregistered-cases','feature-cases','full-family-cases','extension-controls','alternative-cases'):
 cases=load(stem+'.json')
 refs=rows(stem+'-reference-both.jsonl')
 assert len(refs)==2*len(cases)
 for i,case in enumerate(cases):
  for j,mode in enumerate(('default','forced')):
   r=refs[2*i+j]
   assert r['id']==case['id'] and r['mode']==mode and r['rc']==0 and r['stderr']=='' and r['ok']
   assert json.loads(r['stdout'])==r['actual']==r['expected']==case['expected']
 print(stem,'production references exact',len(refs))
for stem,default,forced,admitted,expected_refusals in (
 ('preregistered-cases','probe.jsonl','probe-forced.jsonl',18,{'frontend:header':7,'frontend:statement':10}),
 ('feature-cases','feature-probe.jsonl','feature-probe-forced.jsonl',3,{'frontend:header':1,'integer-type':1,'frontend:statement':6,'frontend:condition:syntax':1,'nonterminal-expression':1}),
 ('full-family-cases','full-family-probe.jsonl','full-family-probe-forced.jsonl',0,{'frontend:header':34}),
 ('extension-controls','extension-controls-probe-default.jsonl','extension-controls-probe-forced.jsonl',0,{'frontend:header':4}),
 ('alternative-cases','alternative-probe.jsonl',None,0,{'frontend:condition:unsupported-scope':1,'record-fields':1}),
):
 cases=load(stem+'.json'); a=rows(default)
 assert len(a)==len(cases)
 if forced: assert (root/default).read_bytes()==(root/forced).read_bytes()
 refusals=collections.Counter()
 admits=0
 for x,c in zip(a,cases):
  assert x['id']==c['id']
  if x['admitted']:
   assert x['count']>0 and x['reason']==''
   assert json.loads(x['result'])==c['expected']
   admits+=1
  else:
   assert x['count']==0 and x['reason'] and not x['result']
   refusals[x['reason']]+=1
 assert admits==admitted and refusals==expected_refusals,(stem,admits,refusals)
 print(stem,'actual admits',admits,'refusals',dict(refusals),'paired route exact' if forced else 'default only')
print('all receipts exact')
