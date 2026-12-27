# Direct/context contract: exhaustive source-indexed dispositions, not a production decoder.
import collections,hashlib,json,re,subprocess,sys
from pathlib import Path
PIN='4201fdd5ccafb958839a81aa25558a671ed31d9c'
root=Path(sys.argv[1]);out=Path(sys.argv[2]);schema_path=Path(sys.argv[3])
def sha(b):return hashlib.sha256(b).hexdigest()
def req(ok,m):
    if not ok:raise ValueError(m)
def git(*args):return subprocess.check_output(['git','-C',str(root),*args])
req(git('rev-parse','HEAD').decode().strip()==PIN,'exact source pin')
raw=schema_path.read_bytes();req(sha(raw)=='084d6a110cc53c06c99bb464aa6940a4ec8c24bf1bc112625b0d1918599bf46a','LAB94 schema pin')
schema=json.loads(raw)
F='src/runtime/eval/indexed/full.rs';P='src/runtime/eval/indexed/full/';I=P+'program_image.rs';S=P+'schemes.rs';V=P+'value_materialization.rs';G=P+'guard_schemes.rs';C=P+'scheme_values.rs';M='src/runtime/eval/indexed/semantic.rs';VS=P+'verify_schemes.rs'
sources={}
def source(path):
    if path not in sources:
        b=git('show',PIN+':'+path);sources[path]=(b.decode(),git('rev-parse',PIN+':'+path).decode().strip())
    return sources[path]
for path,identity in schema['source_blobs'].items():
    text,blob=source(path);req(blob==identity['git_blob'] and sha(text.encode())==identity['sha256'],'source blob mismatch')
# Each range anchors precise producer/consumer behavior. All remain source-role
# disposition only unless a separate immutable observed decoder gates them.
E={
 'packed':(F,64489,64535,'WordRole'),
 'driver':(F,6850,7171,'intern_location(span)'),
 'driver_owner':(F,128,142,'DRIVER_OWNER_BIT'),
 'block':(F,23170,23202,'block.flags'),
 'body':(F,6590,6611,'body_id'),
 'facts':(F,6485,6544,'store.slot_type_facts.push(raw)'),
 'slot':(F,6325,6407,'slot_and_flags: slot'),
 'link':(F,6181,6203,'self.store.links.push'),
 'location':(F,7337,7350,'self.locations'),
 'params':(F,23204,23235,'cold.validation'),
 'annotation':(F,25560,25737,'registered_calls.insert'),
 'root':(F,6672,6678,'encode_driver_program'),
 'starts':(F,1570,1589,'function_instruction_starts'),
 'schema_req':(F,24912,24945,'requirement_schema_roots.push'),
 'binders':(S,922,972,'self.store.scheme_row_lacks.push(name)'),
 'binder_map':(C,215,246,'output.push(*mapping.get(parameter)'),
 'effects':(S,758,780,'FullEffectTerm { binder'),
 'arguments':(S,1169,1242,'binder: binder.0'),
 'app_arg':(S,998,1035,'StaticArgumentKind::Named(name)'),
 'method':(S,1094,1108,'scheme_method_slots.extend'),
 'scheme_types':(S,1485,1679,'FullSchemeTypeNode'),
 'schema_ownership':(S,887,903,'root.scheme_owner'),
 'schema_default':(S,1840,1895,'constructor_template'),
 'schema_children':(S,1760,1818,'FullSchemeSchemaComponentTag::UnionMember'),
 'wrapper':(S,1378,1475,'FullWrapper::ProcCompletion'),
 'operation':(S,1055,1087,'FullSealedOperation::Field'),
 'material':(V,54,120,'FullMaterializationEdge'),
 'material_guard':(V,122,140,'record_guard_call_origins'),
 'guard':(G,112,154,'FullGuardScope'),
 'guard_sites':(G,170,198,'target = match site'),
 'guard_call':(G,199,231,'call.function = function.raw()'),
 'guard_target':(S,1123,1132,'FullGuardCallTarget::Scope'),
 'guard_arg':(S,1152,1166,'record_guard_call_origins'),
 'row_fields':(S,1951,1971,'intern_string'),
 'semantic':(M,163,185,'type_extra'),
 'semantic_extra':(M,1698,1857,'type_extra'),
 'semantic_sig':(M,1930,1973,'signature_extra'),
 'semantic_owner':(M,305,324,'scheme_callable_count'),
 'validation':(F,7404,7414,'self.intern_string(&check.name)'),
 'schema_check':(VS,1914,1946,'expectation.scheme_owner'),
}
def evidence(key):
    path,lo,hi,anchor=E[key];text,blob=source(path);part='\n'.join(text.splitlines()[lo-1:hi])
    req(anchor in part,'anchor drift '+key)
    return {'path':path,'git_blob':blob,'line_start':lo,'line_end':hi,'source_range_sha256':sha(part.encode()),'anchor':anchor}
# Explicit role declaration keyed by the actual LAB94 descriptor path projected
# to its parent field; no automatic name-to-ID heuristic.
TABLE={}
def assign(keys,domain,representation,anchor,condition='owner/semantic verification required'):
    for key in keys.split():
        req(key not in TABLE,'duplicate disposition '+key)
        TABLE[key]={'domain':domain,'representation':representation,'condition':condition,'source':anchor}
assign('raw.extra','packed dependent words','contextual tag/shape','packed','generated shape roles; contextual Raw remains held')
assign('raw.driver_root','driver program','one-based u32 or NONE','root','NONE when no driver; verify program count')
assign('raw.slot_type_facts','semantic TypeId','one-based u32 or NONE','facts','unique slot fact, NONE means no unique fact')
assign('raw.function_instruction_starts','instruction range start','zero-based boundary u32','starts','committed not NONE; <= tags length; owner range')
assign('raw.scheme_callable_binders','type/row/effect destination binder ordinal','zero-based scoped ordinal','binder_map','target range selects separate namespace; not global IDs')
assign('raw.scheme_row_lacks','String field spelling','one-based IrStringId','binders','row lacks name, no path rewrite')
assign('raw.scheme_method_slots','method argument slot ordinal','zero-based scoped ordinal','method')
assign('raw.call_application_slots','callee argument or omitted slot ordinal','zero-based scoped ordinal','arguments')
assign('raw.requirement_schema_roots','prepared schema index (map first)','zero-based u32','schema_req','paired FullSchemeSchemaExpectationId; preserve unique owner')
assign('raw.registered_calls','instruction index map key','zero-based u32','annotation')
assign('semantic.scheme_callable_count','scheme callable owner-local cardinality','count u32','semantic_owner')
assign('semantic.type_extra','type-specific dependent words','tag-selected payload','semantic_extra','union TypeIds, module exports, bounds; requires exhaustive semantic visitor')
assign('semantic.signature_extra','signature packed words','typed count/parameter/effect frame','semantic_sig','Name param symbols, TypeId, effects, flags; LAB64 partial actual domain check')
assign('FullBlock.result','reserved block result','must equal NONE','block')
assign('FullBlock.owner','executable owner','one-based function or high-bit one-based driver step or NONE','driver_owner')
assign('FullDriverStep.instruction_start','instruction range start','zero-based boundary','driver')
assign('FullDriverStep.slot_count','frame slot cardinality','count','driver')
assign('FullDriverStep.location','location','one-based IrLocationId','driver')
assign('FullDriverStep.effects FullDriverRegion.effects FullDriverProgram.effects','effect mask','bitset','driver')
assign('FullDriverStep.registered_module_type','semantic module TypeId','one-based or NONE','driver','Use step only, actual module type')
assign('FullDriverWriter.binding_identity','lexical binding identity','zero-based u32','driver','writer required; verify lexical owner')
assign('FullCapture.binding_identity','lexical binding identity','zero-based u32 or NONE','slot','capture may NONE; verify lexical owner')
assign('FullDriverWriter.slot','driver binding slot','zero-based or NONE','driver','LetRecord slot, other writer NONE')
assign('FullFunction.body','function-owned statement block','one-based IrBlockId','body','exact flag3 and owner function (LAB94 proved actual)')
assign('FullFunction.slot_count','frame slot count','count','facts')
assign('FullFunction.checked_return_type','semantic TypeId','one-based or NONE','slot','ground checked result; scheme no fact')
assign('FullCheckedExprType.instruction FullCheckedCallTarget.instruction','instruction index','zero-based','annotation')
assign('FullParamCold.param','parameter index','zero-based','params','sorted unique and in bounds')
assign('FullParamCold.default','lowered value index','zero-based or NONE','params')
assign('FullParamCold.validation','validation index','zero-based or NONE','params')
assign('FullCapture.slot_and_flags','slot index plus mutability','u31 slot + high mutable bit','slot')
assign('FullCapture.use_location','location','one-based or NONE','slot')
assign('FullLink.contract','semantic TypeId','one-based','link','Type::Callable contract; namespace/member separate String roles')
assign('FullSchemeTypeNode.first','SchemeTypeTag-selected domain','tag-dependent u32','scheme_types','Ground semantic TypeId; SchemeCallable relation index; Callable monotype index; Parameter type binder; Record row-tail or NONE; Union zero; unary/binary/Validated child scheme type')
assign('FullSchemeTypeNode.second','SchemeTypeTag-selected domain','tag-dependent u32','scheme_types','Map/Result second scheme type; Validated validation index; other zero')
assign('FullEffectParameter.id FullSchemeTypeParameter.id FullSchemeRowParameter.id','authored scheme parameter identity','namespace-specific scalar id','binders')
assign('FullEffectParameter.binder FullSchemeTypeParameter.binder FullSchemeRowParameter.binder','local scheme binder position','namespace-specific zero-based ordinal','binders')
assign('FullEffectTerm.binder','effect binder position','scoped zero-based ordinal','effects')
assign('FullEffectArgument.binder FullTypeArgument.binder FullRowArgument.binder','callee binder identity','namespace-specific authored id','arguments')
assign('FullSchemeApplicationReturn.instruction FullSchemeApplicationCall.instruction FullSchemeBodyFact.instruction FullSchemeCallableCall.instruction','instruction index','zero-based','annotation')
assign('FullSchemeApplicationReturn.application FullSchemeApplicationCall.application','application requirement ordinal','scoped ordinal','annotation')
assign('FullSchemeApplicationReturn.envelope','application return envelope ordinal','scoped ordinal','annotation','exact owner envelope binding requires verifier')
assign('FullSchemeTypeParameter.iteration_item FullSchemeTypeParameter.iteration_error','scheme type index','zero-based or NONE','binders','iteration policy dictates absence/propagated error')
assign('FullSchemeSchemaExpectation.constructor_instruction','instruction index','zero-based or NONE','schema_default')
assign('FullSchemeSchemaExpectation.ground_parameter_slot','ground function parameter ordinal','zero-based or NONE','facts')
assign('FullSchemeSchemaExpectation.scheme_owner','FullSchemeId','zero-based or NONE','schema_ownership')
assign('FullSchemeSchemaExpectation.scheme_parameter','scheme parameter ordinal','scoped zero-based or NONE','schema_ownership')
assign('FullSchemeSchemaExpectation.requirement_owner','prepared schema index','zero-based or NONE','schema_req')
assign('FullSchemeSchemaExpectation.constructor_template','schema template index','zero-based or NONE','schema_default')
assign('FullSchemeSchemaChild.name','component-selected spelling/union index/absence','Field/CallableParameter one-based String; UnionMember raw ordinal; others NONE','schema_children')
assign('FullCallInstantiation.instruction','instruction index','zero-based','annotation')
assign('FullWrapperField.name','String field spelling','one-based IrStringId','wrapper')
assign('FullRowArgument.tail','row binder position or closed','scoped ordinal or NONE','arguments')
assign('FullSchemeCallableCall.relationship','scheme callable relationship index','zero-based','annotation')
assign('FullValueMaterialization.instruction','instruction index','zero-based or NONE','material')
assign('FullValueMaterialization.root FullMaterializationEdge.node','materialization node index','zero-based','material')
assign('FullMaterializationNode.leaf','materialization leaf index','zero-based or NONE','material','Callable only; other NONE')
assign('FullMaterializationEdge.name','owner-kind selected field spelling or absence','Record/Module one-based String; other NONE','material')
assign('FullMaterializationLeaf.relationship','scheme callable relationship index','zero-based','material')
assign('FullGuardScope.id FullGuardScope.parent','owner-local guard scope ordinal','zero-based parent optional NONE','guard')
assign('FullGuardScope.binding_ordinal','guard child ordinal','scoped zero-based','guard')
assign('FullGuardScope.source_instruction FullGuardScope.comparison_instruction FullGuardOutput.instruction FullGuardRead.instruction','guard-site instruction index','zero-based or NONE','guard_sites')
assign('FullGuardCall.instruction','guard call instruction index','zero-based or NONE','guard_call')
assign('FullGuardCall.function','IrFunctionId','one-based or NONE','guard_call')
assign('FullGuardCall.leaf','materialization leaf index','zero-based or NONE','material_guard','call vs value role; ordinary call passes NONE')
assign('FullApplicationArgumentKind.Named.0','String argument spelling','one-based IrStringId','app_arg','named argument spelling')
assign('FullApplicationBinding.Forwarded.0','forwarded application requirement ordinal','scoped zero-based','arguments')
assign('FullWrapper.Field.detail','wrapper_fields index','zero-based','wrapper')
assign('FullWrapper.Handler.detail','wrapper_handlers index','zero-based','wrapper')
assign('FullWrapper.Capture.detail','wrapper_captures index','zero-based','wrapper')
assign('FullWrapper.KeyValidation.operation FullWrapperContribution.KeyValidation.0','operation requirement ordinal','scoped ordinal','wrapper')
assign('FullWrapper.KeyValidation.detail','wrapper_key_validations index','zero-based','wrapper')
assign('FullWrapper.ProcCompletion.group FullWrapperBoundary.ProcCompletion.group','wrapper completion group ordinal','owner scoped','wrapper')
assign('FullWrapper.ProcCompletion.detail','wrapper_completions index','zero-based','wrapper')
assign('FullWrapperContribution.KeyValidationBoundary.0','wrapper requirement ordinal','scoped ordinal','wrapper')
assign('FullSealedOperation.TargetVariant.name FullSealedOperation.Field.name','String variant/field spelling','one-based IrStringId','operation')
assign('FullSealedOperation.Index.constant_key','String constant record key spelling','one-based or NONE','operation')
assign('FullSchemeBodyFactValue.Operation.0 FullSchemeBodyFactValue.Method.0 FullSchemeBodyFactValue.Wrapper.0','requirement ordinal (variant scoped)','owner-local ordinal','annotation')
assign('FullSchemeBodyFactValue.CompletionLiftedValue.0 FullSchemeBodyFactValue.CompletionReturnedResult.0 FullSchemeBodyFactValue.CompletionAuthoredOk.0 FullSchemeBodyFactValue.CompletionAuthoredErr.0','completion producer instruction','zero-based','annotation')
assign('FullSchemeBodyFactValue.GuardScope.0','owner-local guard scope ordinal','zero-based','guard_sites')
assign('FullGuardBinding.Call.0','guard call ordinal','scoped zero-based','guard_call')
assign('FullGuardCallTarget.Scope.0 FullGuardCallTarget.Call.0','guard scope or call ordinal selected by variant','owner-local ordinal','guard_target')
# Each custom ImageCodec body is already source-indexed by LAB94; explicitly
# define the wire and child-domain policy, but hold recursive/activation proof.
CUSTOM={
'u8':'u8 scalar; field role contextual','u32':'u32 scalar; context must select dependent domain, never generic relocate',
'u64':'u64 scalar; owner/identity callers may canonicalize','i64':'signed 64-bit payload, preserve bits',
'usize':'u64 wire checked host conversion; contextual count/offset/slot',
'bool':'u8 exact 0/1','NonZeroU32':'u32 nonzero; caller domain distinct from sentinel rule',
'[T;N]':'N elements in order; no count; recursive child roles',
'Option<T>':'u8 tag 0 absent/1 child; reject unknown','Vec<T>':'u32 count; ordered child elements',
'Box<T>':'transparent child codec','Arc<T>':'transparent child codec','crate::sema::types::Composite<T>':'transparent child codec',
'Arc<[T]>':'u32 count; ordered child elements',
'String':'u32 bytes count + strict UTF8; inline field context controls owner vs literal',
'Arc<str>':'u32 bytes count + strict UTF8; inline field context controls owner vs literal',
'(A,B)':'ordered pair recursively visiting both child roles',
'BTreeMap<K,V>':'u32 count; source key Ord then value; decoder rejects duplicate, does not independently require input order; re-sort after identity remap',
'BTreeSet<K>':'u32 count; source key Ord; decoder rejects duplicate, re-sort after identity remap',
'Name':'canonical Symbol u32 via ImageWriter.symbol/ImageReader.symbol, distinct from IrStringId',
'FunctionName':'u8 choice 0 Name or 1 namespace Name/member Name; qualified namespace semantic owner',
'SourceId':'u32 source ordinal; module layout if present else whole source map ordinal; source binding required',
'Span':'SourceId + u64 start/end with UTF8 boundaries and source-byte extent; source content identity required',
'FullTag':'u8 registered instruction tag, source macro variants',
'FullPatternTag':'u8 registered pattern tag, source macro variants',
'RuntimeOp':'u16 exact registered operation; registry pin identity and admissibility',
'crate::sema::schemes::MethodRequirementKind':'u8 choice 0 family u8 /1 registered named u16 /2 registered overloaded function u16, source registry',
'crate::sema::types::ModuleType':'exports map + exact bool; source module origin intentionally Unknown on decode',
'crate::map_key::MapKey':'u8 tag 0 UTF8 /1 i64 /2 bool /3 byte array /4 PathValue bytes /5 duration; key order semantic, no root rewrite',
'PathValue':'counted path bytes PathValue::new validation; ordinary value bytes are not physical source metadata',
'FloatValue':'u64 exact IEEE bits',
'RegexValue':'inline String pattern; recompilation validation; ordinary pattern preserved',
'LoweredValue':'u8 choice 0 Null,1 Bool,2 Int,3 Float,4 Duration,5 Str,6 Bytes,7 Path,8 Regex,9 Set,10 List,11 SharedList,12 Record,13 Map,14 Tag; nested key order and nominal Tag identity; other runtime values unsupported',
'PreparedConstantOrigin<TypeId>':'u8 choice 0 record constructor option and Name-field map,1 list map,2 map-key map,3 tag map; recursive source/TypeId owner held',
'PreparedConstantValue<TypeId>':'LoweredValue plus optional origin; recursive',
'crate::modules::cli::CliDescriptorPlan':'u8 Options policy/schema or Commands schema/optional fallback; CLI value recursively sorted record fields, rebuild normalization',
'crate::runtime::eval::ModuleCallPlan':'u8 tag0 SignatureCli only; child prepare',
'crate::modules::cli::SignatureDefault':'u8 tag0 runtime value or1 computed inline text (literal/source syntax distinction); verify child',
'crate::modules::cli::PreparedSignatureCli':'signature params/description/name/help/span; prepare from decoded inputs; owned SourceId span',
'crate::sema::schemes::RegisteredCallPlan':'optional receiver/name/registry signature index/argument slots/checks; registry ordering exact build identity; semantic checked-plan consistency required',
'crate::sema::types::SchemeCallableId':'canonical owner u64 (first-use sequence) plus owner-local u32 index; not raw global identity',
'crate::sema::validated::IntRange':'low/high i64; reject reversed range',
'crate::sema::validated::ValidatedType':'Validation + base Type; constructor validates legality',
'crate::sema::effects::CallableEffects':'u80 unknown or1 direct bitmask+ordered canonical effect variable/mask map; identity remap in first-use sequence and sort; reject invalid bits/empty masks',
'schemes::FullSchemeSchemaInstance':'TypeDefId source/module closure ordinal + argument range',
'schemes::FullSchemeSchemaDefinition':'TypeDefId + typed params/result/context/default map; Name key order and prepared constant index',
'crate::syntax::arena::TypeDefId':'u32 definition index with module-layout remap, reject MAX; source-qualified declaration binding required',
'crate::sema::constants::SchemaComponent':'u8 0/7 Name,9 u32 ordinal,1..6/8 tag-only; nominal field/parameter spelling distinct from raw union member',
'crate::sema::constants::SchemaInstance<T>':'definition+arguments child domain; declared definition owner',
'crate::sema::constants::SchemaExpectation<T>':'instances+children recursive; component key Ord and duplicate rejection',
'crate::sema::check::SchemaSemantics':'0 structural Type,1 retained,2 content Type/defaults/alias; canonical_defaults tagged literal-vs-family role from LAB48',
'crate::sema::check::SchemaIdentity':'optional module inline text + canonical Name + schema semantics; typed source module path only',
'crate::runtime::eval::require::PreparedModuleSchema':'ty/context/identities child codec; source-qualified identity and binding ownership',
'crate::runtime::eval::require::PreparedSchema':'u8 tags0 UnknownFields,1 Validate,2 Record,3 List,4 Map,5 Optional,6 WireEnum,7 Union,8 Validated,9 Set,10 Module; recursive Name/Type/schema/map key and owner roles, unknown refuses'
}
def contexts():
    out=[]
    def scan(node,key,path):
        if node.get('context')=='unresolved dependency domain':out.append((key,path))
        for j,x in enumerate(node.get('items',[])):scan(x,key,path+'.items.'+str(j))
    for layer,prefix in [('raw_full_rows','raw'),('semantic_fields','semantic')]:
        for f in schema[layer]:scan(f['shape'],prefix+'.'+f['field'],layer+'.'+f['field']+'.shape')
    for layer in ('image_structs','image_enums'):
        for r in schema[layer]:
            name=r['type'].rsplit('::',1)[-1]
            if layer=='image_structs':
                for f in r.get('typed_fields',[]):scan(f['shape'],name+'.'+f['field'],layer+'.'+r['type']+'.'+f['field']+'.shape')
            else:
                for v in r['variants']:
                    for f in v.get('typed_fields',[]):scan(f['shape'],name+'.'+v['name']+'.'+f['field'],layer+'.'+r['type']+'.'+v['name']+'.'+f['field']+'.shape')
    req(len(out)==110 and len({path for _,path in out})==110,'exact raw-context descriptor inventory')
    return out
def aliases():
    # Re-use exact previously archived source syntax fragment parser, not its
    # top-level entrypoint; force explicit fully qualified declaration path.
    p=Path(sys.argv[4]).read_bytes()
    req(sha(p)=='f2994224d7eced8858aa11ffc160bb3300415398d5d34efce00f6b16113b4df4','LAB94 extractor source pin')
    ns={'__name__':'lab94_definitions'};exec(p.decode()[:p.decode().index('if __name__==')],ns)
    out={}
    chosen={
      'schemes::FullOperationBinding':('src/sema/schemes.rs','SealedOperationBinding'),
      'schemes::FullMethodBinding':('src/sema/schemes.rs','SealedMethodBinding'),
      'schemes::FullWrapperBinding':('src/sema/wrapper_operation.rs','WrapperBinding'),
      'Type':('src/sema/types.rs','Type')}
    for key,(path,name) in chosen.items():
        if key!='Type':
            text,blob=source(S)
            needle='use crate::sema::'+('wrapper_operation' if name=='WrapperBinding' else 'schemes')+'::'+name+' as '+key.rsplit('::',1)[1]+';'
            req(text.count(needle)==1,'exact alias declaration')
        text,blob=source(path);masked=ns['mask'](text)
        hits=list(re.finditer(r'\benum\s+'+name+r'\s*\{',masked));req(len(hits)==1,'exact qualified enum')
        m=hits[0];start=m.end()-1;end=ns['endgroup'](masked,start);decls={}
        for v in ns['split'](masked[start+1:end]):
            q=re.match(r'(\w+)\s*',v);req(bool(q),'variant declaration');vn=q[1];pos=q.end();fields=[]
            if pos<len(v):
                req(v[pos] in '({','nonstandard variant');z=ns['endgroup'](v,pos);req(z==len(v)-1,'variant end')
                if v[pos]=='{':fields=ns['fields'](v[pos+1:z])
                else:fields=[{'field':str(j),'type':ns['norm'](x)} for j,x in enumerate(ns['split'](v[pos+1:z]))]
            req(vn not in decls,'duplicate variant');decls[vn]=fields
        expected=next(x for x in schema['image_enums'] if x['type']==key)['variants']
        req(set(decls)=={x['name'] for x in expected},'source/wire variant mismatch')
        rows=[]
        for record in expected:
            actual=decls[record['name']]
            req(len(actual)==len(record['field_names']),'source/wire arity')
            if record['style']=='named':
                req([x['field'] for x in actual]==record['field_names'],'named order mismatch')
            rows.append({'ordinal':record['ordinal'],'name':record['name'],'fields':actual,
                         'wire_names':record['field_names']})
        out[key]={'source':path,'git_blob':blob,'line':masked[:m.start()].count('\n')+1,'variants':rows,
                  'status':'exact source declaration join; recursive role checks still required'}
    return out
def main():
    inv=contexts()
    missing={key for key,_ in inv}-TABLE.keys();extra=TABLE.keys()-{key for key,_ in inv}
    req(not missing and not extra,'mapping mismatch missing='+str(sorted(missing))+' extra='+str(sorted(extra)))
    contexts_out=[]
    for k,path in inv:
        row=TABLE[k];contexts_out.append({'path':path,'field_key':k,**row,'status':'source-indexed; actual domain proof still held' ,'evidence':evidence(row['source'])})
    # All custom ImageCodec implementations exact body hash and source signature.
    rowmap={x['type']:x for x in schema['custom_image_codecs']}
    req(set(rowmap)==set(CUSTOM),'custom codec disposition completeness')
    custom=[]
    txt,blob=source(I)
    for key,row in rowmap.items():
        custom.append({**row,'git_blob':blob,'wire_contract':CUSTOM[key],'status':'source codec contract; recursive/domain proof held'})
    al=aliases()
    def reject(f):
        try:f()
        except ValueError:return True
        raise AssertionError('negative accepted')
    def exact_keys(actual,expected):
        req(len(actual)==len(set(actual)) and set(actual)==set(expected),'mapping set')
    keys=[p for _,p in inv]
    tests={'missing':reject(lambda:exact_keys(keys[:-1],keys)),
        'extra':reject(lambda:exact_keys(keys+['unknown'],keys)),
        'duplicate':reject(lambda:exact_keys(keys+[keys[0]],keys)),
        'unknown_disposition':reject(lambda:exact_keys(list(CUSTOM)[:-1],list(rowmap))),
        'actual_four_alias_joins':len(al)==4,
        'canonical_symbol_not_String':CUSTOM['String']!=CUSTOM['Name'],
        'explicit_map_order': 're-sort' in CUSTOM['BTreeMap<K,V>']}
    req(all(tests.values()),'controls')
    report={'format':'LAB101-DIRECT-CONTEXT/1','activation':False,'pin':PIN,'lab94_schema_sha':sha(raw),
        'contexts':contexts_out,'custom_codecs':custom,'resolved_declaration_joins':al,'tests':tests}
    out.write_text(json.dumps(report,indent=2)+'\n')
    print('contexts',len(contexts_out),'custom',len(custom),'alias variants',{k:len(v['variants']) for k,v in al.items()})
if __name__=='__main__':main()
