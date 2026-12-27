from pathlib import Path
import json,re
out=Path(__file__).resolve().parent
s=(out/'tr-source.xsh').read_text()
def fn(n):return re.search(r'^pure '+n+r'\(.*?^\}\n',s,re.M|re.S).group(0)
def decl(k,n):return re.search(r'^'+k+' '+n+r' = .*$',s,re.M).group(0)+'\n'
names=('compare','add','subtract','total','contains','value_at')
closure=decl('type','Count')+decl('type','Run')+decl('const','ZERO')+'\n'.join(fn(n) for n in names)
(out/'tr-closure.xsh').write_text(closure)
base=10**9; max_u64=2**64-1
def c(n):assert 0<=n<=max_u64;return dict(major=n//base,minor=n%base)
def lit(n):
 v=c(n);return '{major: %d, minor: %d}'%(v['major'],v['minor'])
def rlit(rs):return '['+', '.join('{byte: %d, count: %s, character_class: %s}'%(b,lit(n),json.dumps(k)) for b,n,k in rs)+']'
def selection(rs,p):
 pos=0
 for b,n,k in rs:
  pos+=n
  if p<pos:return b
 return rs[-1][0]
cases=[]
def case(id,kind,expr,expected,entry=None):
 script=closure+'\npure main() -> '+kind+' {\n  '+expr+'\n}\n'
 observer='print (json.encode(main())?)\n' if kind=='Count' else 'print main()\n'
 cases.append(dict(id=id,source=script+observer,expected=expected,oracle='success'))
pairs=[(0,0),(0,1),(1,0),(base-1,base-1),(base-1,1),(base,base-1),(2*base-1,1),(max_u64,0),(max_u64,max_u64),(2**63-1,base)]
# keep limb arithmetic within original actual signed limb domain, no total integer bound.
def count(n):return dict(major=n//base,minor=n%base)
for i,(a,b) in enumerate(pairs):
 case(f'compare-{i}','Int',f'compare({lit(a)}, {lit(b)})',(a>b)-(a<b))
 if i in (0,2,3,4,6,7,8,9):case(f'add-{i}','Count',f'add({lit(a)}, {lit(b)})',count(a+b))
 if a>=b:case(f'subtract-{i}','Count',f'subtract({lit(a)}, {lit(b)})',count(a-b))
lists=[[],[(65,base-1,'alpha'),(66,2,'')],[(1,0,'')],[(7,0,''),(8,1,''),(9,0,''),(10,2,'digit')],[(i,base-1 if i%2==0 else 1,'alpha' if i==0 else '') for i in range(16)],[(1,max_u64,'')]]
for i,rs in enumerate(lists):
 # Empty source literal supplies contextual List[Run] through the actual donor call.
 case(f'total-{i}','Count',f'total({rlit(rs)})',count(sum(x[1] for x in rs)))
 for wanted in (0,rs[0][0] if rs else 255,rs[-1][0] if rs else 254):
  if any(x['id']==f'contains-{i}-{wanted}' for x in cases):continue
  case(f'contains-{i}-{wanted}','Bool',f'contains({rlit(rs)}, {wanted})',any(x[0]==wanted for x in rs))
 if rs:
  cumulative=sum(x[1] for x in rs)
  points={0,max(0,cumulative-1),cumulative}
  if len(rs)>1:points|={max(0,rs[0][1]-1),rs[0][1]}
  for p in sorted(points):case(f'value-at-{i}-{p}','Int',f'value_at({rlit(rs)}, {lit(p)})',selection(rs,p))
# Fully present closure false observers; prevent an always-true observer.
for id,expr in [('compare-wrong','compare({major: 1, minor: 0}, {major: 0, minor: 999999999}) == 0'),('contains-wrong','contains([{byte: 65, count: {major: 0, minor: 1}, character_class: ""}], 66)'),('nested-total-wrong','total([{byte: 65, count: {major: 0, minor: 999999999}, character_class: ""}, {byte: 66, count: {major: 0, minor: 2}, character_class: ""}]).minor == 2'),('index-wrong','value_at([{byte: 65, count: {major: 0, minor: 1}, character_class: ""}], {major: 0, minor: 1}) == 66')]:case(id,'Bool',expr,False)
(out/'family.json').write_text(json.dumps(cases,indent=2,ensure_ascii=False)+'\n')
