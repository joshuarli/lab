import copy,importlib.util,json,os,pathlib,subprocess,sys
from audit import BASE,PIN,XSH,DIGESTS,APPEND,EXPORT,sha,canonical,get,check,external,bundle
P=pathlib.Path
def run():
 repo,bin,source,prior,out=map(P,sys.argv[1:6]);out=out.resolve()
 assert sha(bin.read_bytes())==XSH
 src=get(source,'0c60b972e935149251e3fc5e5d83bfad66521455c56cd91a6b9ac272db0923a6').decode()
 get(prior,'0fbab327760a6e35abbdf333e72bbe063740cc9c2f8920d9a900af78721d6c5f')
 spec=importlib.util.spec_from_file_location('prior_audit',prior);checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
 out.mkdir(exist_ok=False)
 files={}
 for n,h in DIGESTS.items():
  if n=='ci116-cases.json':continue
  b=subprocess.check_output(['git','-C',str(repo),'show',PIN+':'+BASE+n]);assert sha(b)==h;files[n]=b
 plain=subprocess.check_output(['git','-C',str(repo),'show',PIN+':'+BASE+'export_certificates.xsh'])
 assert sha(plain)=='7fc84645eb7db561a3759d3268fac6a392d363670543e27db8b2947b8f82cb2e'
 cases=[{'id':'mixed-owned','source':src,'oracle':'success','reference_status':0,'reference_stdout':'15\n','reference_error':'success'}]
 def obs(tag,appended):
  d=out/tag;d.mkdir()
  for n,b in files.items():(d/n).write_bytes(b+APPEND.encode() if appended and n=='pipeline.xsh' else b)
  (d/'observe.xsh').write_bytes(EXPORT.encode() if appended else plain)
  (d/'cases.json').write_bytes(canonical(cases))
  env={**os.environ,'XSH_MODULE_PATH':str(d),'XSH_PREPARED_CACHE':'off'};env.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
  cp=subprocess.run(['nice','-n','10',str(bin.resolve()),'observe.xsh','--','cases.json'],cwd=d,env=env,capture_output=True,timeout=90)
  (d/'stdout').write_bytes(cp.stdout);(d/'stderr').write_bytes(cp.stderr);assert cp.returncode==0 and not cp.stderr
  rows=list(map(json.loads,cp.stdout.splitlines()));assert len(rows)==1 and rows[0]['id']=='mixed-owned'
  return rows[0],sha(cp.stdout)
 a,ash=obs('plain',False);b,bsh=obs('observed',True)
 assert {k:b[k] for k in ('id','program','certificate')}==a and a['program']['admitted']
 b['layouts']=[json.loads(x) for x in b['layouts']]
 assert [f['name'] for f in b['program']['functions']]==['mixed','main']
 tags=['Bool','Int','List[Int]','Bool','Bool','List[Int]','List[Int]','Int']
 assert b['program']['functions'][0]['slot_types']==tags,b['program']['functions'][0]['slot_types']
 assert b['program']['functions'][0]['params']==tags[:3] and b['program']['functions'][1]['slots']==0
 assert b['layouts'][0]=={'ints':2,'bools':3,'aggregates':3,'address':[{'kind':k,'column':c} for k,c in zip(tags,[0,0,0,1,2,1,2,1])]}
 why,count=check(b['program'],b['certificate'],b['layouts'],checker);assert why is None,why
 code=b['program']['functions'][0]['code']
 for j in (3,4):
  assert any(i['op']=='store' and i['arg']==j for i in code) and any(i['op']=='load' and i['arg']==j for i in code)
 assert count['store_bools']>=2 and count['store_aggregates']>=1
 row=bundle(b,sha(src.encode()))
 assert external(row,row['source_sha256'],row['program_sha256'],checker) is None
 controls=[]
 def mutate(name,fn,rebind=False):
  x=copy.deepcopy(row);fn(x)
  if rebind:x['layouts_sha256']=sha(canonical(x['layouts']))
  why=external(x,row['source_sha256'],row['program_sha256'],checker);assert why,name;controls.append({'id':name,'rejected':why})
 def swap(x):x['layouts'][0]['address'][3]['column'],x['layouts'][0]['address'][4]['column']=x['layouts'][0]['address'][4]['column'],x['layouts'][0]['address'][3]['column']
 mutate('swap-bool-columns',swap,True)
 mutate('alias-bool-column',lambda x:x['layouts'][0]['address'][4].__setitem__('column',1),True)
 mutate('wrong-bool-type',lambda x:x['layouts'][0]['address'][3].__setitem__('kind','Int'),True)
 # Alter actual Boolean literal argument at caller, retaining original program digest.
 pc=next(i for i,r in enumerate(row['program']['functions'][1]['code']) if r['op']=='bool')
 mutate('stale-bool-argument',lambda x:x['program']['functions'][1]['code'][pc].__setitem__('arg',0))
 (out/'result.json').write_bytes(canonical({'plain_sha256':ash,'observed_sha256':bsh,'counts':count,'bundle':row,'controls':controls}))
 print(count,controls)
if __name__=='__main__':run()
