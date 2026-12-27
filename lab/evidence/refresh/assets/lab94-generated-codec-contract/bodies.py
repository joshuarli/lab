# Source-defined residual function-body block audit; original images only.
from pathlib import Path
import sys,hashlib,json
def digest(b):return hashlib.sha256(b).hexdigest()
source=Path(sys.argv[13]).read_bytes()
assert digest(source)=='d164d5f1f2b9746e6c3fafb63dbedb3a1b878af0ccc64b69c47646ad620e7e80'
exec(source.decode()[:source.decode().index('if __name__==')])
prior94=json.loads(read_pin(sys.argv[14],'274b0b94f525e23fd493d1de6dae4742b0d5c374032d30f90c21bbd736dcd55e'))
def body_words(func,block_id,blocks,extra,tags,stmt_tags,visited):
    req(1<=block_id<=len(blocks),'function body block identity')
    start,n,result,owner,flags,reserved=blocks[block_id-1]
    req(flags==3 and result==NONE and owner==func+1 and reserved==bytes(3),'function body provenance/range flags')
    req(start<=len(extra) and 1<=n<=len(extra)-start,'function body range')
    req(extra[start]==n-1,'function body count/endpoint')
    req(all(i not in visited for i in range(start,start+n)),'function body overlap')
    for w in extra[start+1:start+n]:
        req(w<len(tags) and tags[w] in stmt_tags,'function body statement category')
    return {start:'FunctionBody.count',**{p:'FunctionBody.Stmt' for p in range(start+1,start+n)}}
def tests():
    def reject(f):
        try:f()
        except ValueError:return True
        raise AssertionError('negative accepted')
    b=[(0,2,NONE,1,3,bytes(3))]
    def run(blocks=b,xs=[1,0],tags=[120],visited=set()):
        return body_words(0,1,blocks,xs,tags,{120},visited)
    checks={'exact':run()=={0:'FunctionBody.count',1:'FunctionBody.Stmt'},
      'wrong_owner':reject(lambda:run([(0,2,NONE,2,3,bytes(3))])),
      'wrong_flags':reject(lambda:run([(0,2,NONE,1,1,bytes(3))])),
      'overlap':reject(lambda:run(visited={1})),
      'count':reject(lambda:run(xs=[2,0])),
      'wrong_instruction_category':reject(lambda:run(tags=[24])),
      'instruction_out_of_bounds':reject(lambda:run(xs=[1,1])),
      'truncated':reject(lambda:run(xs=[1])),
      'unexpected_result':reject(lambda:run([(0,2,0,1,3,bytes(3))]))}
    req(all(checks.values()),'body controls');return checks
def run():
    out=Path(sys.argv[6]);report={'synthetic':tests(),'pairs':{}}
    stmt={r['ordinal'] for r in schema['packed']['instruction']['rows'] if r['mode']=='Stmt'}
    req(bool(stmt),'stmt source category')
    for case,arm,blob,pool in inputs():
        rr,seen,base=scan(blob,pool)
        old=prior94['pairs'][case][arm];req(rr['image_sha']==old['image_sha'],'same original')
        for k in ('actual_tag_rows','fully_shape_visited_rows','unique_shape_visited_words','word_roles','declared_frame_gap_words'):
            req(rr[k]==old[k],'prior exact visitation mismatch '+k)
        src,syms,body=ns48['headers'](blob);_,a,_=ns48['prefix'](body,len(src))
        v=ns57['vectors'];extra=[w[0] for w in v(body,a,'extra','I')];tags=[w[0] for w in v(body,a,'tags','B')]
        blocks=v(body,a,'blocks','4IB3s');r=ns48['Reader'](body);r.i=a['functions'][0];n=r.count(45)
        claimed=set();new={}
        for func in range(n):
            r.u();r.select(2);r.u() # name, contract
            r.take(16) # params + captures ranges
            bodyid=r.u();r.take(16) # slot_count/facts/return type
            req(bodyid not in claimed,'duplicate function body owner');claimed.add(bodyid)
            q=body_words(func,bodyid,blocks,extra,tags,stmt,collections.ChainMap(seen,new))
            req(not new.keys()&q.keys(),'body owner overlap');new.update(q)
        req(r.i==a['functions'][2],'function row endpoint')
        req({i+1 for i,b in enumerate(blocks) if b[4]&2}==claimed,'function body flag exhaustion')
        combined=len(seen)+len(new)
        summary={'image_sha':sha(blob),'functions':n,'prior_visited_words':len(seen),'function_body_words':len(new),
           'function_body_count_words':n,'function_body_statement_words':len(new)-n,
           'all_extra_words':len(extra),'still_unvisited_words':len(extra)-combined,'combined_full_frame_roles':combined==len(extra)}
        report['pairs'].setdefault(case,{})[arm]=summary;out.write_text(json.dumps(report,indent=2)+'\n')
        print(case,arm,summary,flush=True)
if __name__=='__main__':run()
