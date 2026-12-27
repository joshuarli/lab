"""Read-only actual donor compile/verify + separate genuine XSH source references."""
import base64,copy,gzip,hashlib,json,os,pathlib,subprocess,sys
from schema_audit import verify,canonical,sha
P=pathlib.Path
XSH='67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d'
SOURCES={'pipeline.xsh':'803f4bbc6d75996a4d2a5af02c20f228bdd997ed2d75e0009acfa08d968533ec','schemas.xsh':'dffe3fb633caec3417c1ab7745bafd06085c61168876aa529f7143aaeee30b13','parser.xsh':'0dafad38b701a8c3e5c339446da433ba7919909019ce2dfec493acfad4fb5e89','control_parser.xsh':'4c365eb9ecc94d11367fb3ddb40b18d77207046098d414fb9f5fef6876bc730f','function_parser.xsh':'06e15edf20003028ad0b99391cd07cfc258ea4d276e2e01c6fdb9a791305e02f','lexer.xsh':'921ade11e774b353dbc5f324604aa7d8204d09418e5b5b910d8bf2662b3a16c0','numeric.xsh':'1655eff080a18e8eddb2cd660c31f3304c583e31274f768ee43ad54b6dfc8343'}
INPUTS={'source-cohort.json':'8a1d6f526ab9bc842b42f9f244f08e0895338da85ceee6938d5e0e36b821dd04','check-only.json':'d28e949f113a72f71e0d12d4d159fb4f585f3045a37541c7e157a9e9a308501f','binding-only.json':'02de9f5d333f84cd57a4c31d462eb8b04489a619861e320b730045bffab20821','owned-reference.json':'6509b006423577077b2dac57a43066865bb25b14f6ce0e3f9c0b8ff72133e312'}
EXPORT='''use pipeline
type Case = {id: Str, source: Str, oracle: Str, reference_status: Int, reference_stdout: Str, reference_error: Str, source_sha256: Str}
type Receipt = {id: Str, program: pipeline.Program, verified: Bool}
for case in json.read(fp"{args[0]}")?.require(List[Case])? {
  let program = pipeline.compile(case.source)
  print ${json.encode(Receipt(id:case.id,program:program,verified:pipeline.verify_program(program)))?}
}
'''
CHECK='''use pipeline
type Case = {id: Str, program: pipeline.Program, want: Bool, current_expected: Bool}
type Receipt = {id: Str, verified: Bool}
for case in json.read(fp"{args[0]}")?.require(List[Case])? {
  print ${json.encode(Receipt(id:case.id,verified:pipeline.verify_program(case.program)))?}
}
'''
def read(p,h):
 b=p.read_bytes();assert sha(b)==h,(str(p),sha(b),h);return b
def run():
 source,bin,frozen,out=map(P,sys.argv[1:5]);source=source.resolve();bin=bin.resolve();frozen=frozen.resolve();out=out.resolve()
 assert sha(bin.read_bytes())==XSH
 actual_source={n:read(source/n,h) for n,h in SOURCES.items()}
 data={n:json.loads(read(frozen/n,h)) for n,h in INPUTS.items()}
 cohort=data['source-cohort.json'];controls=data['check-only.json'];bound=data['binding-only.json'];new=data['owned-reference.json']
 previous=json.loads(gzip.decompress(base64.b64decode((source/'reference-all.json.gz.b64').read_bytes())))
 payload=json.loads(gzip.decompress(base64.b64decode((source/'payload-controls/reference.json.gz.b64').read_bytes())))
 assert sha(gzip.decompress(base64.b64decode((source/'reference-all.json.gz.b64').read_bytes())))=='cb248a8abde850f83eb2514d2b3cff5943ef76a5e15d4610000b6743cf44e106'
 assert sha(gzip.decompress(base64.b64decode((source/'payload-controls/reference.json.gz.b64').read_bytes())))=='14a6b61d0366092cae6ef97ed4c51e252f33d82aed93290df842a496c9dda14e'
 old={r['id']:r for r in previous+payload+new}
 for r in cohort:
  assert sha(r['source'].encode())==r['source_sha256']
  assert all(r[k]==old[r['id']][k] for k in ('source','oracle','reference_status','reference_stdout','reference_error'))
 out.mkdir(exist_ok=False)
 for n,b in actual_source.items():(out/n).write_bytes(b)
 for n,b in data.items():(out/n).write_bytes(canonical(b))
 (out/'export.xsh').write_text(EXPORT);(out/'check.xsh').write_text(CHECK)
 env={**os.environ,'XSH_PREPARED_CACHE':'off','XSH_MODULE_PATH':str(out)};env.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
 # Only genuinely authored valid source reference goes to executing the pinned original product. No IR or mutant.
 refs=[]
 for r in new:
  f=out/(r['id']+'.xsh');f.write_bytes(r['source'].encode())
  for force in (False,True):
   e=dict(env)
   if force:e['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
   cp=subprocess.run(['nice','-n','10',str(bin),f.name],cwd=out,env=e,capture_output=True,timeout=30)
   refs.append({'id':r['id'],'force':force,'rc':cp.returncode,'stdout':cp.stdout.decode(),'stderr':cp.stderr.decode(),'source_sha':r['source_sha256']})
 (out/'reference-result.json').write_bytes(canonical(refs))
 # A differing reference holds the new source, never changes expected oracle.
 holds={r['id'] for r in refs if r['rc']!=next(x['reference_status'] for x in new if x['id']==r['id']) or r['stdout']!=next(x['reference_stdout'] for x in new if x['id']==r['id']) or r['stderr']}
 def invoke(script,arg):
  cp=subprocess.run(['nice','-n','10',str(bin),script,'--',arg],cwd=out,env=env,capture_output=True,timeout=90)
  (out/(script+'.stdout')).write_bytes(cp.stdout);(out/(script+'.stderr')).write_bytes(cp.stderr);assert cp.returncode==0 and not cp.stderr
  rows=list(map(json.loads,cp.stdout.splitlines()));assert len(rows)==len({r['id'] for r in rows})
  return {r['id']:r for r in rows}
 c=invoke('export.xsh','source-cohort.json');m=invoke('check.xsh','check-only.json')
 assert set(c)=={r['id'] for r in cohort} and set(m)=={r['id'] for r in controls}
 results=[];checked=[]
 for r in cohort:
  obs=c[r['id']];p=obs['program']
  if p['admitted']:
   a=verify(p)
  else:
   assert p['functions']==[] and p['schemas']==[] and p['observer']=='' and p['reason'];a=None
  results.append({'id':r['id'],'program':p,'incumbent_verified':obs['verified'],'certificate':a,'oracle':r['oracle'],'reference_held':r['id'] in holds})
 # Original old typed verifier prediction mismatches are findings, not silently adjusted.
 for r in controls:
  a=verify(r['program']);orig=m[r['id']]['verified']
  checked.append({'id':r['id'],'audit':a,'original_verified':orig,'independent_expected':r['want'],'original_expected':r['current_expected']})
  assert a['accepted']==r['want'],(r['id'],a)
 bb=[]
 for r in bound:
  a=verify(r['expected_program']);b=verify(r['changed_program']);old=sha(canonical(r['expected_program']));new=sha(canonical(r['changed_program']))
  assert a['accepted'] and b['accepted'] and old!=new
  bb.append({'id':r['id'],'typed_valid_both':True,'expected_program_digest':old,'changed_program_digest':new,'stale_identity_rejected':True})
 result={'source_hashes':SOURCES,'inputs':INPUTS,'source_refs':refs,'reference_holds':sorted(holds),'cases':results,'controls':checked,'binding':bb}
 (out/'result.json').write_bytes(canonical(result))
 print({'source_holds':sorted(holds),'admitted':sum(x['program']['admitted'] for x in results),'certified':sum(bool(x['certificate'] and x['certificate']['accepted']) for x in results),'source_differences':[(x['id'],x['program']['reason']) for x in results if (x['program']['admitted']!=(x['oracle']!='refuse'))],'certificate_holds':[(x['id'],x['certificate']['reason']) for x in results if x['certificate'] and not x['certificate']['accepted']],'controls':len(checked),'original_prediction_diffs':[(x['id'],x['original_verified'],x['original_expected']) for x in checked if x['original_verified']!=x['original_expected']],'bindings':len(bb)})
if __name__=='__main__':run()
