"""Generate exact owned check-only Program controls; never invoke runtime."""
import copy, json, pathlib, hashlib
P=pathlib.Path
def canonical(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def f(name,kind):return {'name':name,'kind':kind}
def v(name,*fields):return {'name':name,'fields':list(fields)}
def s(name,kind,fields=[],variants=[]):return {'name':name,'kind':kind,'fields':fields,'variants':variants}
SCHEMAS=[
 s('Alpha','record',[f('n','Int'),f('flag','Bool'),f('label','Str')]),
 s('Twin','record',[f('n','Int'),f('flag','Bool'),f('label','Str')]),
 s('Tone','enum',variants=[v('Quiet'),v('Code',f('_0','Int'),f('_1','Bool'))]),
 s('Fault','error',variants=[v('Bad',f('code','Int'),f('message','Str')),v('Empty',f('message','Str'))]),
 s('OtherFault','error',variants=[v('Bad',f('code','Int'),f('message','Str'))]),
]
def i(op,arg=0,data=[],kind=''):return {'op':op,'arg':arg,'data':data,'kind':kind}
def fn(name,code,ret='Int',slots=[],args=[]):return {'name':name,'params':args,'return_type':ret,'slots':len(slots),'slot_types':slots,'code':code}
def p(functions,schemas=SCHEMAS,observer=''):return {'admitted':True,'reason':'','functions':functions,'schemas':schemas,'observer':observer}
def main(code,ret='Int',slots=[],args=[]):return fn('main',code,ret,slots,args)
# Source order Bool, Str, Int; canonical fields Int Bool Str.
record=[i('bool',1),i('text',data=[120]),i('int',7),i('record-build',0,[1,2,0]),i('record-field',0,[0]),i('return')]
err=[i('int',7),i('text',data=[195,169]),i('variant-build',3,[0]),i('result-err',kind='Result[Int]'),i('return')]
schema_cases=[]
def control(id,program,want,original):
 schema_cases.append({'id':id,'program':copy.deepcopy(program),'want':want,'current_expected':original})
def alter(id,program,change,want=False,original=False):
 x=copy.deepcopy(program);change(x);control(id,x,want,original)
rec=p([main(record)])
control('valid-record-permutation',rec,True,True)
# Actual distinct schema family: other Fault.Bad is intentional observer; no false domain rejection.
cross=p([main(err,'Result[Int]')],observer='OtherFault.Bad')
control('valid-distinct-family-observer',cross,True,True)
same=p([main(err,'Result[Int]')],observer='Fault.Bad')
control('valid-same-family-observer',same,True,True)
# Direct typed payloads not admissible top-level render, but valid internal calls/unwrap/equality.
callee=fn('get_tone',[i('int',9),i('bool',1),i('variant-build',2,[1]),i('result-ok',kind='Result[Tone,Fault]'),i('return')],'Result[Tone,Fault]')
caller=main([i('call',0),i('result-is-ok'),i('return')],'Bool')
control('valid-internal-enum-result',p([callee,caller]),True,True)
# Propagation with nonempty lower stack and differing success type; error widening to Error.
rfn=fn('get_record',record[:4]+[i('result-ok',kind='Result[Alpha,Fault]'),i('return')],'Result[Alpha,Fault]')
rmain=main([i('int',3),i('call',0),i('result-try'),i('record-field',0,[0]),i('+'),i('result-ok',kind='Result[Int]'),i('return')],'Result[Int]')
prop=p([rfn,rmain],observer='Fault.Bad')
control('valid-err-widen-and-prefix',prop,True,True)
# Exact typed aggregate parameter and prior-call signature.
idfn=fn('id',[i('load',0),i('return')],'Alpha',['Alpha'],['Alpha'])
callmain=main(record[:4]+[i('call',0),i('record-field',0,[0]),i('return')])
call=p([idfn,callmain]);control('valid-nominal-call',call,True,True)
# Branch initialized both sides, typed aggregate stored on exact slot.
branch=main([i('bool',0),i('jump-false-pop',7)]+record[:4]+[i('store',0),i('jump',6)]+record[:4]+[i('store',0),i('load',0),i('record-field',0,[0]),i('return')],slots=['Alpha'])
control('valid-both-arms-initialized-record',p([branch]),True,True)
# Malformed source-schema encoding and field/constructor identities.
alter('duplicate-schema',rec,lambda a:a['schemas'].append(copy.deepcopy(a['schemas'][0])))
alter('duplicate-record-field',rec,lambda a:a['schemas'][0]['fields'].append(copy.deepcopy(a['schemas'][0]['fields'][0])))
alter('noncanonical-enum-field',rec,lambda a:a['schemas'][2]['variants'][1]['fields'][0].__setitem__('name','data'))
alter('enum-global-collision',rec,lambda a:a['schemas'].append(s('OtherTone','enum',variants=[v('Code',f('_0','Int'))])))
alter('nested-schema-field',rec,lambda a:a['schemas'][0]['fields'][2].__setitem__('kind','Twin'))
alter('schema-owner-out-of-range',rec,lambda a:a['functions'][0]['code'][3].__setitem__('arg',99))
alter('wrong-record-permutation-types',rec,lambda a:a['functions'][0]['code'][3].__setitem__('data',[0,1,2]))
alter('duplicate-record-permutation',rec,lambda a:a['functions'][0]['code'][3].__setitem__('data',[1,1,0]))
alter('wrong-nominal-projection-owner',rec,lambda a:a['functions'][0]['code'][4].__setitem__('arg',1))
alter('projection-index-oob',rec,lambda a:a['functions'][0]['code'][4].__setitem__('data',[3]))
alter('projection-extra-index',rec,lambda a:a['functions'][0]['code'][4].__setitem__('data',[0,1]))
alter('wrong-call-nominal-argument',call,lambda a:a['functions'][1]['code'][3].__setitem__('arg',1))
alter('wrong-error-family',same,lambda a:a['functions'][0]['code'][3].__setitem__('kind','Result[Int,OtherFault]'))
alter('wrong-variant-index',same,lambda a:a['functions'][0]['code'][2].__setitem__('data',[99]))
alter('wrong-variant-payload-type',same,lambda a:a['functions'][0]['code'].__setitem__(0,i('bool',1)))
alter('wrong-text-utf8',same,lambda a:a['functions'][0]['code'][1].__setitem__('data',[255]))
alter('noncanonical-result-text',same,lambda a:a['functions'][0]['code'][3].__setitem__('kind','Result[Int,Error]'))
# Existing typed verifier does not authenticate unused operand channels.
alter('unused-kind-on-int',rec,lambda a:a['functions'][0]['code'][2].__setitem__('kind','Alpha'),original=True)
alter('unused-arg-on-result',same,lambda a:a['functions'][0]['code'][3].__setitem__('arg',33),original=True)
alter('unused-data-on-return',rec,lambda a:a['functions'][0]['code'][-1].__setitem__('data',[9]),original=True)
alter('unused-kind-on-field',rec,lambda a:a['functions'][0]['code'][4].__setitem__('kind','Twin'),original=True)
# Entry observer constraints absent from original per-function verifier.
alter('missing-checked-observer',same,lambda a:a.__setitem__('observer',''),original=True)
alter('unknown-observer-family',same,lambda a:a.__setitem__('observer','Nope.Bad'),original=True)
alter('unknown-observer-variant',same,lambda a:a.__setitem__('observer','Fault.Unknown'),original=True)
alter('non-error-observer',same,lambda a:a.__setitem__('observer','Tone.Quiet'),original=True)
alter('observer-on-scalar-entry',rec,lambda a:a.__setitem__('observer','Fault.Bad'),original=True)
alter('result-family-missing-message',same,lambda a:a['schemas'][4]['variants'][0]['fields'].pop(),original=True)
control('direct-observer-bytes',p([main([i('bytes',data=[255]),i('result-ok',kind='Result[Bytes]'),i('return')],'Result[Bytes]')],observer='Fault.Bad'),False,True)
control('direct-observer-enum',p([main([i('variant-build',2,[0]),i('result-ok',kind='Result[Tone]'),i('return')],'Result[Tone]')],observer='Fault.Bad'),False,True)
bytes_rec=s('Blob','record',[f('raw','Bytes')])
control('direct-observer-record-bytes',p([main([i('bytes',data=[1]),i('record-build',5,[0]),i('result-ok',kind='Result[Blob]'),i('return')],'Result[Blob]')],SCHEMAS+[bytes_rec],'Fault.Bad'),False,True)
control('direct-str-main-outside-entry',p([main([i('text',data=[120]),i('return')],'Str')]),False,True)
# Typed/inits and source-level whole-program boundary.
control('uninitialized-record',p([main([i('load',0),i('record-field',0,[0]),i('return')],slots=['Alpha'])]),False,True)
control('wrong-main-parameter',p([main([i('load',0),i('record-field',0,[0]),i('return')],slots=['Alpha'],args=['Alpha'])]),False,True)
control('optional-return-abi',p([fn('internal',[i('bytes',data=[7]),i('int',0),i('byte-at'),i('return')],'OptionalInt'),main([i('int',1),i('return')])]),False,True)
control('hidden-handler',p([main([i('jump',2),i('handler'),i('int',3),i('return')])]),False,True)
# Earlier callee changes unrelated error at propagation terminal; success typed result checked.
badprop=copy.deepcopy(prop)
badprop['functions'][1]['return_type']='Result[Int,OtherFault]'
badprop['functions'][1]['code'][-2]['kind']='Result[Int,OtherFault]'
control('wrong-checked-terminal-error',badprop,False,False)
control('unchecked-try-return',p([rfn,main([i('call',0),i('result-try'),i('record-field',0,[0]),i('return')])]),False,False)
# Source identity envelope controls: these *remain welltyped*; old identity must reject.
def bound_controls():
 base=copy.deepcopy(rec)
 # Swap ordered schema slots while updating owner to preserve nominal meaning—different exact Program.
 reorder=copy.deepcopy(base);reorder['schemas'][0],reorder['schemas'][1]=reorder['schemas'][1],reorder['schemas'][0]
 for inst in reorder['functions'][0]['code']:
  if inst['op'] in ('record-build','record-field'):inst['arg']=1
 # Observer changing existing valid cross-family value, same shape.
 changed=copy.deepcopy(same);changed['observer']='OtherFault.Bad'
 # Same nominal layout and operand types, distinct field semantics: two same-typed slots.
 fields=[f('a','Int'),f('b','Int')]
 q=p([main([i('int',1),i('int',2),i('record-build',0,[0,1]),i('record-field',0,[0]),i('return')])],[s('Pair','record',fields)])
 q2=copy.deepcopy(q);q2['functions'][0]['code'][2]['data']=[1,0]
 return [{'id':id,'expected_program':x,'changed_program':y,'typed_valid_both':True} for id,x,y in [('stale-schema-order',base,reorder),('stale-observer-family',same,changed),('stale-same-type-field-permutation',q,q2)]]
if __name__=='__main__':
 root=P('/tmp/lab143-schema-audit')
 (root/'check-only.json').write_bytes(canonical(schema_cases));(root/'binding-only.json').write_bytes(canonical(bound_controls()))
 print(len(schema_cases),sum(x['want'] for x in schema_cases),len(bound_controls()))
