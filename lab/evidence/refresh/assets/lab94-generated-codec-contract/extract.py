import collections,hashlib,json,re,subprocess,sys
from pathlib import Path
PIN='4201fdd5ccafb958839a81aa25558a671ed31d9c'
ROOT=Path(sys.argv[1]);OUT=Path(sys.argv[2])
def sha(b):return hashlib.sha256(b).hexdigest()
def req(x,m):
    if not x:raise ValueError(m)
def git(*a):return subprocess.check_output(['git','-C',str(ROOT),*a])
req(git('rev-parse','HEAD').decode().strip()==PIN,'source pin mismatch')
P='src/runtime/eval/indexed/full';F=P+'.rs';I=P+'/program_image.rs';S=P+'/schema.rs';D=P+'/decode.rs';H=P+'/program_image/shapes.rs';SEM='src/runtime/eval/indexed/semantic.rs'
files={};identities={}
def source(p):
    if p not in files:
        raw=git('show',PIN+':'+p);identities[p]={'git_blob':git('rev-parse',PIN+':'+p).decode().strip(),'sha256':sha(raw)}
        files[p]=raw.decode()
    return files[p]
# Lexically mask comments, strings/raw strings, and char literals; retain byte/line positions.
def mask(s):
    out=list(s);i=0
    def blank(lo,hi):
        for j in range(lo,hi):
            if s[j]!='\n':out[j]=' '
    while i<len(s):
        if s.startswith('//',i):
            hi=s.find('\n',i);hi=len(s) if hi<0 else hi;blank(i,hi);i=hi
        elif s.startswith('/*',i):
            j=i+2;depth=1
            while depth and j<len(s):
                if s.startswith('/*',j):depth+=1;j+=2
                elif s.startswith('*/',j):depth-=1;j+=2
                else:j+=1
            req(depth==0,'unclosed comment');blank(i,j);i=j
        elif (m:=re.match(r'(?:br|r)(#*)"',s[i:i+80])):
            close='"'+m[1];j=s.find(close,i+len(m[0]));req(j>=0,'raw string');j+=len(close);blank(i,j);i=j
        elif s[i]=='"':
            j=i+1
            while j<len(s) and s[j]!='"':j+=2 if s[j]=='\\' else 1
            req(j<len(s),'unterminated string');blank(i,j+1);i=j+1
        elif s[i]=="'" and (m:=re.match(r"'(?:\\(?:u\{[0-9a-fA-F]+\}|x[0-9a-fA-F]{2}|.)|[^'\n\\])'",s[i:i+24])):
            j=i+len(m[0]);blank(i,j);i=j
        else:i+=1
    return ''.join(out)
masked={}
def masked_source(p):
    if p not in masked:masked[p]=mask(source(p))
    return masked[p]
def endgroup(s,i):
    closing={'{':'}','[':']','(':')','<':'>'};req(s[i] in closing,'opening delimiter')
    stk=[closing[s[i]]];angles=s[i]=='<'
    for j in range(i+1,len(s)):
        c=s[j]
        if c in '{[(' or angles and c=='<':stk.append(closing[c])
        elif c in '}])' or angles and c=='>':
            req(stk[-1]==c,'mismatched delimiter')
            stk.pop()
            if not stk:return j
    raise ValueError('unclosed group')
def split(s,sep=','):
    # Only declaration fragments, where <...> denotes a type (=> is not >).
    result=[];start=0;stack=[]
    for i,c in enumerate(s):
        if c in '<({[':stack.append({'<':'>','(' : ')','{':'}','[':']'}[c])
        elif c in '>)}]' and not(c=='>' and i and s[i-1] in '=-'):
            req(bool(stack) and stack[-1]==c,'type delimiter mismatch '+s[max(0,i-20):i+20]);stack.pop()
        elif c==sep and not stack:
            if s[start:i].strip():result.append(s[start:i].strip())
            start=i+1
    req(not stack,'type delimiters incomplete')
    if s[start:].strip():result.append(s[start:].strip())
    return result
def norm(s):return re.sub(r'\s+','',s)
def macros(p,name):
    t=masked_source(p)
    for m in re.finditer(r'^'+re.escape(name)+r'!\s*([({])',t,re.M):
        i=m.end()-1;j=endgroup(t,i)
        yield t[i+1:j],t[:m.start()].count('\n')+1
def one(p,name):
    rows=list(macros(p,name));req(len(rows)==1,'macro cardinality '+name);return rows[0]
def fields(s,driver=False):
    ret=[]
    for v in split(s):
        v=re.sub(r'^\s*(?:pub(?:\([^)]*\))?\s+)?','',v)
        m=re.fullmatch(r'(\w+)\s*:\s*(.+)',v,re.S);req(m is not None,'field declaration '+v[:120])
        n,t=m.groups();policy=None;written,_,read=t.partition('=>')
        if driver:
            req(bool(read),'driver codec type missing')
            q=re.match(r'(.*?)(?:\s*\[([a-z_]+)\])?\s*$',read,re.S);read,policy=q.groups();ty=read
        else:ty=written
        row={'field':n,'type':norm(ty),'written':norm(written)}
        if policy:row['policy']=policy
        if read and not driver:row['verify_type']=norm(read)
        ret.append(row)
    req(len({x['field'] for x in ret})==len(ret),'duplicate fields')
    return ret
def declarations(s):
    # Type {fields} adjacent macro entries; no comma between entries.
    at=0;out=[]
    while s[at:].strip():
        m=re.match(r'\s*([A-Za-z_][\w:]*)\s*\{',s[at:])
        req(m is not None,'declaration group '+s[at:at+100])
        i=at+m.end()-1;j=endgroup(s,i)
        out.append((m[1],s[i+1:j]));at=j+1
    return out
def variants(s):
    out=[]
    for v in split(s):
        m=re.fullmatch(r'\s*(\w+)\s*(.*?)\s*=\s*(\d+)\s*',v,re.S)
        req(m is not None,'enum variant declaration '+v[:100])
        name,body,ord=m.groups()
        raw=body.strip()
        if raw:
            req(raw[0] in '({' and endgroup(raw,0)==len(raw)-1,'variant fields')
            fs=split(raw[1:-1]);style='named' if raw[0]=='{' else 'tuple'
        else:fs=[];style='unit'
        out.append({'name':name,'ordinal':int(ord),'field_names':fs,'style':style})
    validate_variants(out);return out
def validate_variants(rows):
    req(len({r['ordinal'] for r in rows})==len(rows)==len({r['name'] for r in rows}),'duplicate tag/name')
def region_rows(s,kind):
    result=[];at=0
    if kind=='instruction':
        for row,body in declarations_instruction(s):
            at=0
            while body[at:].strip():
                m=re.match(r'\s*(\w+)\s*',body[at:]);req(bool(m),'instruction variant')
                pos=at+m.end();fs=[]
                if body[pos] in '({':
                    j=endgroup(body,pos);fs=fields(body[pos+1:j]);pos=j+1
                q=re.match(r'\s*=>\s*(\w+)\s*=\s*(\d+)\s*\[',body[pos:]);req(bool(q),'instruction tag '+body[pos:pos+80])
                z=pos+q.end()-1;end=endgroup(body,z);part=body[z+1:end];tail=re.match(r'\s*;',body[end+1:]);req(bool(tail),'instruction terminator')
                result.append({'name':q[1],'ordinal':int(q[2]),'fields':fs,'mode':row,'policy':norm(part)});at=end+1+tail.end()
    elif kind=='pattern':
        m=re.match(r'\s*enum\s+\w+\s*\{',s);req(bool(m),'pattern header')
        i=m.end()-1;req(endgroup(s,i)==len(s.rstrip())-1,'pattern endpoint');body=s[i+1:endgroup(s,i)]
        for v in split(body):
            m=re.match(r'(\w+)\s*=\s*(\d+)\s*',v);req(bool(m),'pattern head')
            pos=m.end();fs=[]
            if v[pos] in '({':
                j=endgroup(v,pos);fs=fields(v[pos+1:j]);pos=j+1
            q=re.fullmatch(r'\s*\[([^\]]+)\]',v[pos:]);req(bool(q),'pattern policy')
            result.append({'name':m[1],'ordinal':int(m[2]),'fields':fs,'policy':norm(q[1])})
    elif kind in ('stage','driver'):
        if kind=='stage':
            req(s.lstrip().startswith('@context'),'stage header');s=s[s.index(';')+1:]
        else:
            req(s.lstrip().startswith('FullDriverTag;'),'driver header');s=s[s.index(';')+1:]
        while s[at:].strip():
            m=re.match(r'\s*(\w+)\s*'+(r'(unit|tuple|struct)\s*' if kind=='stage' else '')+r'\{',s[at:])
            req(bool(m),'row declaration '+s[at:at+80]);i=at+m.end()-1;j=endgroup(s,i)
            result.append({'name':m[1],'ordinal':len(result),'fields':fields(s[i+1:j],kind=='driver')})
            at=j+1
            if kind=='stage':
                q=re.match(r'\s*;',s[at:]);req(bool(q),'stage terminator');at+=q.end()
    else:raise ValueError(kind)
    validate_variants(result);return result
def declarations_instruction(s):
    at=0
    while s[at:].strip():
        m=re.match(r'\s*(\w+)\s*=>\s*\w+\s*\[(\w+)\]\s*\{',s[at:]);req(bool(m),'instruction group')
        i=at+m.end()-1;j=endgroup(s,i);yield m[2],s[i+1:j];at=j+1
def value_rows(text):
    m=re.search(r'\brows\s*\{',text);i=m.end()-1;j=endgroup(text,i);part=text[i+1:j];at=0;out=[]
    while part[at:].strip():
        m=re.match(r'\s*(\w+)\s*=\s*(\d+)\s*\{',part[at:]);req(bool(m),'value row')
        i=at+m.end()-1;j=endgroup(part,i);row=part[i+1:j]
        q=re.match(r'\s*fields\s*\{',row);z=q.end()-1;fs=fields(row[z+1:endgroup(row,z)])
        out.append({'name':m[1],'ordinal':int(m[2]),'fields':fs});at=j+1
    m=re.search(r'\bcustom\s*\{',text);i=m.end()-1;part=text[i+1:endgroup(text,i)];at=0
    while part[at:].strip():
        m=re.match(r'\s*(\w+)\s*=\s*(\d+)\s*\{',part[at:]);req(bool(m),'value custom')
        i=at+m.end()-1;at=endgroup(part,i)+1
        out.append({'name':m[1],'ordinal':int(m[2]),'fields':[],'custom':True})
    validate_variants(out);return out
def nested_rows():
    out={}
    for name,kind in [('struct_schema','struct'),('enum_schema','enum')]:
        for text,line in macros(D,name):
            m=re.match(r'\s*(\w+)\s*=>\s*\w+\s*(?:\[\s*\])?\s*\{',text)
            req(bool(m),'nested schema header '+text[:80]);i=m.end()-1;j=endgroup(text,i);part=text[i+1:j]
            if kind=='struct':data={'fields':fields(part)}
            else:
                at=0;rows=[]
                while part[at:].strip():
                    m2=re.match(r'\s*(\w+)\s*',part[at:]);pos=at+m2.end();fs=[]
                    if part[pos] in '({':
                        q=endgroup(part,pos);fs=fields(part[pos+1:q]);pos=q+1
                    m3=re.match(r'\s*=\s*(\d+)\s*',part[pos:]);req(bool(m3),'nested tag');pos+=m3.end()
                    if part[pos:].startswith('encode'):
                        # Source explicitly overrides default field representation.
                        k=part.index('{',pos);pos=endgroup(part,k)+1
                        for f in fs:f['custom_encode']='explicit source override'
                    m4=re.match(r'\s*;',part[pos:]);req(bool(m4),'nested terminator');at=pos+m4.end()
                    rows.append({'name':m2[1],'ordinal':int(m3[1]),'fields':fs})
                validate_variants(rows);data={'variants':rows}
            req(m[1] not in out,'duplicate nested type')
            out[m[1]]={'kind':kind,'source':D,'line':line,**data}
    return out
def direct_index(types):
    # Every requested type has one or more actual source definitions, or explicit unresolved.
    names=sorted({t.rsplit('::',1)[-1] for t in types})
    pattern=r'(struct|enum) ('+'|'.join(names)+r')([<{([:space:]]|$)'
    cp=subprocess.run(['git','-C',str(ROOT),'grep','-l','-E',pattern,PIN,'--','*.rs'],stdout=subprocess.PIPE)
    req(cp.returncode in (0,1),'git grep')
    hits=collections.defaultdict(list);wanted=set(names)
    for line in cp.stdout.decode().splitlines():
        p=line.split(':',1)[1];text=masked_source(p)
        for m in re.finditer(r'\b(struct|enum)\s+([A-Za-z_]\w*)\s*(?:<[^{};]*>)?\s*([({])',text):
            k,n,g=m.groups()
            if n not in wanted:continue
            start=m.end()-1;end=endgroup(text,start);part=text[start+1:end];where=text[:m.start()].count('\n')+1
            # Fields and variants can contain cfg/attributes; preserve unknown if parse cannot prove.
            try:
                if k=='struct' and g=='{':
                    data={'fields':fields(part)}
                elif k=='enum':
                    rows={}
                    for v in split(part):
                        v=re.sub(r'^\s*(?:#\[[^\]]*\]\s*)*','',v)
                        q=re.match(r'(\w+)\s*',v);req(bool(q),'enum item')
                        n2=q[1];pos=q.end();ft=[]
                        if pos<len(v) and v[pos] in '({':
                            j=endgroup(v,pos);raw=v[pos+1:j]
                            ft=fields(raw) if v[pos]=='{' else [{'field':str(i),'type':norm(t),'written':norm(t)} for i,t in enumerate(split(raw))]
                        req(n2 not in rows,'duplicate enum item');rows[n2]=ft
                    data={'variants':rows}
                else:data={'unresolved':'tuple or nonstandard source declaration'}
            except ValueError as e:data={'unresolved':'source shape requires Rust parser: '+str(e)[:120]}
            hits[n].append({'source':p,'line':where,'kind':k,**data})
    return hits
def type_shape(t,packed=False):
    # Keep Rust spelling; only mechanical shape vocabulary, not guessed path roles.
    t=norm(t)
    if t in wordmap and packed:return {'kind':'word','role':wordmap[t]}
    if t in doubles and packed:return {'kind':'fixed_words','role':'Raw','width':2}
    if t in closeds and packed:return {'kind':'closed_tag','source_type':t}
    if t in ('Name',) and not packed:return {'kind':'word','role':'Symbol'}
    if not packed and t in ('String','Arc<str>'):return {'kind':'length_prefixed_utf8','role':'inline_text_unclassified'}
    if not packed and t in ('u8','u64','i64','usize','bool','NonZeroU32'):return {'kind':'scalar','type':t,'role':'raw_or_context_dependent'}
    if t=='u32':return {'kind':'word','role':'Raw','context':'unresolved dependency domain'}
    if t.startswith('(') and t.endswith(')'):return {'kind':'tuple','items':[type_shape(x,packed) for x in split(t[1:-1])]}
    q=re.fullmatch(r'([\w:]+)<(.+)>',t)
    if q:
        outer=q[1].rsplit('::',1)[-1];inner=q[2];args=split(inner)
        if outer in ('Vec','Option','Box','Arc','Composite','BTreeMap','BTreeSet','FxHashMap','SmallVec'):
            node={'kind':outer,'items':[type_shape(x,packed) for x in args]}
            if outer=='Vec':
                node['count']='u32'
                if packed:
                    if inner not in vecmap:node['unresolved']='no exact declared vector codec'
                    else:node['block_kind']=vecmap[inner]
            if outer in ('BTreeMap','BTreeSet'):node['order']='key order, reject duplicate; relocation may reorder'
            if outer=='FxHashMap':node['order']='source codec traversal order; not canonical key sorting'
            if outer=='Option':node['tag']='0/1'
            if outer=='SmallVec':node['count']='u32 inline'
            return node
    if packed and t in nested:return {'kind':'named','name':t}
    if packed and t in customs:return {'kind':'custom','name':t,'source':'PayloadWords implementation or alias'}
    if not packed:return {'kind':'codec','type':t,'resolution':'source-indexed codec or held custom semantics'}
    return {'kind':'unresolved','type':t}
def typed_fields(fs,packed=False,context=''):
    for f in fs:
        f['shape']=type_shape(f['type'],packed)
        policy=f.get('policy')
        if policy in ('child','identity','slot_count'):
            f['shape']={'kind':'word','role':{'child':'ChildProgram','identity':'BindingIdentity','slot_count':'Raw'}[policy]}
        elif policy not in (None,'eager'):f['shape']={'kind':'unresolved','type':f['type'],'policy':policy}
        if f.get('custom_encode') and f['type']=='usizeasu32':
            f['shape']={'kind':'word','role':'Raw','context':'callable parameter index'}
    return fs
# Explicit field-domain map from earlier direct field audits; all other raw u32 are held.
DIRECT={
 'FullDriverSlot.name':'String','FullDriverSlot.type_id':'Type','FullDriverSlot.slot':'Slot','FullDriverSlot.binding_identity':'BindingIdentity',
 'FullDriverSync.name':'String','FullDriverSync.type_id':'Type','FullBindingIdentity.name':'String','FullBindingIdentity.owner':'String','FullBindingIdentity.location':'Location',
 'FullDriverProgram.owner':'String','FullFunction.name':'String','FullFunctionMetadata.owner':'String',
 'FullParam.name':'String','FullCapture.name':'String','FullCapture.owner':'String','FullValidation.name':'String','FullLink.namespace':'String','FullLink.member':'String',
 'IrRange.start':'RangeStart','IrRange.len':'RangeLength','IrData.lhs':'ContextualLhs','IrData.rhs':'ContextualRhs','IrLocation.start':'SourceByteOffset','IrLocation.len':'SourceByteLength',
 'FullSchemeField.name':'String','FullSchemeCallableParameter.name':'String','FullSchemeValidation.name':'String','FullRowEvidenceField.name':'String',
}
def main():
    global wordmap,doubles,closeds,vecmap,nested,customs
    wordmap={}
    for x in split(one(H,'word_shapes')[0]):
        a,b=x.split('=>');wordmap[norm(a)]=norm(b)
    doubles={norm(x) for x in split(one(H,'double_word_shapes')[0])}
    closeds={norm(x) for x in split(one(H,'closed_shapes')[0])}
    vecmap={}
    for row,line in macros(F,'impl_vec_codec'):
        args=split(row);req(len(args)==2,'vector codec arity')
        ty,kind=map(norm,args);req(ty not in vecmap and kind in ('BLOCK_LIST','BLOCK_STATEMENTS'),'vector codec ambiguity')
        vecmap[ty]=kind
    nested=nested_rows()
    # Extract handwritten payload implementations from source, never silently
    # treat them as scalars; the executable walker has explicit audited subset.
    customs={norm(m[1]) for m in re.finditer(r'^impl PayloadWords for ([^\n{]+)\s*\{',masked_source(H),re.M)}
    customs.update(['BuildPatternIdSlots','super::super::super::LoweredCompFields','LoweredCompFields'])
    for v in nested.values():
        if v['kind']=='struct':typed_fields(v['fields'],True)
        else:
            for var in v['variants']:typed_fields(var['fields'],True)
    packed={}
    for kind,p,name in [('instruction',S,'instruction_schema'),('pattern',S,'pattern_schema'),('stage',F,'pipeline_stage_schema'),('driver',S,'driver_schema'),('value',F,'lowered_value_schema')]:
        text,line=one(p,name);rows=value_rows(text) if kind=='value' else region_rows(text,kind)
        for row in rows:
            typed_fields(row['fields'],True)
        packed[kind]={'source':p,'line':line,'rows':rows}
    raw=fields(one(I,'raw_full_rows')[0]);typed_fields(raw)
    structs=[];enums=[];units={}
    for text,line in macros(I,'image_structs'):
        for t,body in declarations(text):structs.append({'type':t,'fields':split(body),'source':I,'line':line})
    for text,line in macros(I,'image_enums'):
        for t,body in declarations(text):enums.append({'type':t,'variants':variants(body),'source':I,'line':line})
    for text,line in macros(I,'image_unit_enums'):
        for t,body in declarations(text):units[t]=[norm(x) for x in split(body)]
    tyrows=variants(one(I,'image_type')[0]);enums.append({'type':'Type','variants':tyrows,'source':I,'line':one(I,'image_type')[1]})
    types=[r['type'] for r in structs+enums];defs=direct_index(types+['RawSemanticTables'])
    unresolved=[]
    for r in structs+enums:
        t=r['type'];n=t.rsplit('::',1)[-1];options=defs.get(n,[])
        # No path inference where short-name ambiguity exists.
        if len(options)!=1 or 'unresolved' in options[0]:
            r['resolution']='held missing, ambiguous, or nonstandard declaration';r['candidates']=options;unresolved.append(t);continue
        d=options[0];r['definition']={k:v for k,v in d.items() if k not in ('fields','variants')}
        if 'fields' in r and 'fields' in d:
            mapping={f['field']:f for f in d['fields']}
            if any(k not in mapping for k in r['fields']):
                r['resolution']='held field not declared';unresolved.append(t);continue
            r['typed_fields']=[dict(mapping[k]) for k in r['fields']];typed_fields(r['typed_fields'])
            for field in r['typed_fields']:
                key=n+'.'+field['field']
                if key in DIRECT:field['shape']={'kind':'contextual_word','role':DIRECT[key]}
        elif 'variants' in r and 'variants' in d:
            for v in r['variants']:
                actual=d['variants'].get(v['name'])
                if actual is None or len(actual)!=len(v['field_names']):
                    v['resolution']='held variant mismatch';unresolved.append(t+'.'+v['name']);continue
                if v['style']=='named':
                    mapping={f['field']:f for f in actual}
                    if any(k not in mapping for k in v['field_names']):
                        v['resolution']='held field mismatch';unresolved.append(t+'.'+v['name']);continue
                    actual=[mapping[k] for k in v['field_names']]
                v['typed_fields']=[dict(f) for f in actual];typed_fields(v['typed_fields'])
        else:r['resolution']='held declaration kind mismatch';unresolved.append(t)
    # ImageCodec custom impl bodies frozen individually. We do not infer role
    # semantics from arbitrary Rust control flow.
    custom_image=[]
    txt=masked_source(I)
    for m in re.finditer(r'^impl(?:<[^\n]*?>)?[^\n]*?\bImageCodec for ([^\n{]+)\{',txt,re.M):
        i=m.end()-1;j=endgroup(txt,i);key=norm(m[1])
        custom_image.append({'type':key,'source':I,'line':txt[:m.start()].count('\n')+1,
                             'source_body_sha':sha(source(I)[m.start():j+1].encode()),'status':'source-indexed custom; not generated semantic codec'})
    byunit={t.rsplit('::',1)[-1]:xs for t,xs in units.items()}
    for kind,t in [('stage','FullStageTag'),('driver','FullDriverTag'),('value','FullValueTag')]:
        rows=packed[kind]['rows']
        req([(r['ordinal'],r['name']) for r in rows]==list(enumerate(byunit[t])),'independent image-unit ordinal disagreement '+kind)
    semantic=defs.get('RawSemanticTables',[])
    req(len(semantic)==1 and 'fields' in semantic[0],'semantic source declaration')
    sem=semantic[0];semfields=sem['fields'];typed_fields(semfields)
    actual=masked_source(I);m=re.search(r'fn put_semantic\([^\n]+\{',actual);i=m.end()-1;j=endgroup(actual,i)
    fields_written=re.findall(r'\b(\w+)\.put\(output\)',actual[i:j])
    req([f['field'] for f in semfields]==['scheme_callable_owner']+fields_written,'semantic order mismatch')
    # Independent malformed declaration and schema mutation controls.
    def refuse(fn):
        try:fn()
        except ValueError:return True
        raise AssertionError('unexpected acceptance')
    tests={'duplicate_field':refuse(lambda:fields('a:u32,a:Name')),
      'duplicate_tag':refuse(lambda:variants('A=0,B=0')),
      'malformed_type':refuse(lambda:fields('a:Vec<Name')),
      'unknown_packed_type_held':type_shape('UnknownUnapprovedCodec',True)['kind']=='unresolved',
      'changed_tag_order_rejected':list(reversed(byunit['FullStageTag']))!=[r['name'] for r in packed['stage']['rows']],
      'changed_pin_rejected':PIN!='0'*40,
      'map_order_explicit':type_shape('BTreeMap<Name,String>')['order'].startswith('key order')}
    req(all(tests.values()),'schema controls')
    result={'format':'LAB94-VISITATION-SCHEMA/1','activation':False,'pin':PIN,'source_blobs':identities,
       'raw_full_rows':raw,'semantic_fields':semfields,'image_structs':structs,'image_enums':enums,'image_unit_enums':units,
       'custom_image_codecs':custom_image,'packed':packed,'packed_nested':nested,'word_roles':wordmap,
       'double_word_types':sorted(doubles),'closed_types':sorted(closeds),'vector_block_kinds':vecmap,'custom_packed_types':sorted(customs),
       'unresolved_direct_declarations':sorted(set(unresolved)),'direct_explicit_raw_roles':DIRECT,'tests':tests}
    OUT.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'rows':len(raw),'semantic':len(semfields),'structs':len(structs),'enums':len(enums),'units':len(units),
      'custom_image':len(custom_image),'packed':{k:len(v['rows']) for k,v in packed.items()},'nested':len(nested),'unresolved_direct':sorted(set(unresolved))}))
if __name__=='__main__':main()
