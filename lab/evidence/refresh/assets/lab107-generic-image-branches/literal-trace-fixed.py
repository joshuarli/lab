# Trace typed String operands in the actual original family artifacts only.
import sys,hashlib,json,collections
from pathlib import Path
source=Path(sys.argv[18]).read_bytes()
assert hashlib.sha256(source).hexdigest()=='fd487e2b9390facb0217c3ff2435983b897afc9e5628ffb3f2c71d3daf80ee9f'
exec(source.decode()[:source.decode().rindex('\nif __name__==')])
prior=json.loads(pin(sys.argv[19],'65ca8052b262c2efd2452bde53995db835f8b21f671e0d289b8b132f9c5edf01'))
Base=walk['Scan']
class Trace(Base):
    def __init__(self,extra,blocks,domains,strings,syms,target):
        super().__init__(extra,blocks,domains,strings,syms)
        self.target=target;self.path=[];self.hits=[]
    def read(self,p,end,role):
        w,q=super().read(p,end,role)
        if role=='String' and w==self.target+1:self.hits.append({'word_index':p,'raw':w,'path':list(self.path)})
        return w,q
    def walk(self,s,p,end,depth=0):
        k=s['kind']
        if k=='named':
            req(depth<=100,'shape recursion')
            v=walk['schema']['packed_nested'][s['name']];self.path.append(s['name'])
            try:
                if v['kind']=='struct':rows=v['fields']
                else:
                    t,p=self.read(p,end,'ChoiceTag')
                    candidates=[r for r in v['variants'] if r['ordinal']==t]
                    req(len(candidates)==1,'unknown nested variant')
                    rows=candidates[0]['fields'];self.path.append(candidates[0]['name'])
                try:
                    for f in rows:
                        self.path.append(f['field'])
                        try:p=self.walk(f['shape'],p,end,depth+1)
                        finally:self.path.pop()
                finally:
                    if v['kind']!='struct':self.path.pop()
                return p
            finally:self.path.pop()
        self.path.append(k)
        try:return super().walk(s,p,end,depth)
        finally:self.path.pop()
    def traced_row(self,kind,j,row,start,n):
        label=[kind,row['name'],j];self.path=list(label)
        if kind=='pattern' and row['name']=='Text' or kind=='value' and row.get('custom'):
            return super().row(kind,row,start,n)
        a,b=self.region(start,n);self.local={};self.held_constraints.clear();p=a
        for f in row['fields']:
            self.path.append(f['field'])
            try:p=self.walk(f['shape'],p,b)
            finally:self.path.pop()
        req(p==b,'exact generated row endpoint')
        return dict(self.local),dict(self.held_constraints)
def one_arm(k):
    original=next(x for x in execution['artifacts'] if (x['case'],x['arm'])==('family',k))
    row=original['images'][0];blob=pin(ROOT/'artifacts'/'family'/k/row['file'],row['sha'])
    src,syms,body=ns48['headers'](blob);end,a,_=ns48['prefix'](body,len(src))
    ma,_,_,pool=ns48['middle'](body,end);_,items,_,be=ns48['parse_pool'](body,pool,True)
    _,bytes_items,_,bb=ns48['parse_pool'](body,be,False)
    s=ns64['Suffix'](body,bb,len(src),lambda *args:None);s.run();req(s.r.i==len(body),'body endpoint')
    old,physical,base=walk['scan'](blob,pool)
    req(old['actual_tag_rows']==prior['pairs']['family'][k]['packed']['actual_tag_rows'],'prior tag rows')
    literal=str(ROOT/'family'/NAMES['A']/'first.xsh')+'.Choice';req(sha(literal.encode())==execution['literal_sha'],'literal pin')
    matches=[i for i,b in enumerate(items) if b==literal.encode()]
    req(len(matches)==1,'literal pool row')
    i=matches[0]
    v=ns57['vectors'];extra=[w[0] for w in v(body,a,'extra','I')];blocks=v(body,a,'blocks','4IB3s');tags=v(body,a,'tags','B')
    domains={'String':len(items),'Bytes':len(bytes_items),'Location':s.a['locations'][1],'Expr':len(tags),'Stmt':len(tags),'Int':len(tags),'Bool':len(tags),
          'Pattern':a['patterns'][1],'Stage':a['stages'][1],'Value':a['values'][1]}
    scanner=Trace(extra,blocks,domains,items,syms,i);seen={}
    for kind,tk,dk in [('instruction','tags','data'),('pattern','patterns','pattern_data'),('stage','stages','stage_data'),('value','values','value_data'),('driver',None,None)]:
        if kind=='driver':entries=[(r[11],r[0],r[1]) for r in v(body,a,'driver_steps','11IB3s')]
        else:entries=[(t[0],start,n) for t,(start,n) in zip(v(body,a,tk,'B'),v(body,a,dk,'II'))]
        table={r['ordinal']:r for r in walk['schema']['packed'][kind]['rows']}
        for j,(tag,start,n) in enumerate(entries):
            local,_=scanner.traced_row(kind,j,table[tag],start,n)
            for pos,role in local.items():
                req(pos not in seen or seen[pos]==role,'duplicate role');seen[pos]=role
    req(seen==physical,'trace exactly matches original generated visitor')
    relevant=[{**x,'body_offset':base+4*x['word_index']} for x in scanner.hits]
    prior_literal=prior['pairs']['family'][k]['literal_pool_rows'][0]
    return {'image_sha':sha(blob),'pool_index':i,'literal_sha':execution['literal_sha'],'literal_bytes':len(literal.encode()),
            'typed_String_hits':relevant,'prior_selected_literal_sites':prior_literal['literal_sites'],
            'nominal_family_rows':prior_literal['family_rows'],'matched_generated_roles':len(seen)}
out=args[17];receipt={k:one_arm(k) for k in 'AB'}
Path(out).write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
