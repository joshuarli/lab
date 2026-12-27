#!/usr/bin/env python3
"""Owned ordinary lexical examples with explicit token/payload expectations.
No executor, no candidate import, no general lexer implementation.
"""
import itertools,json,pathlib
R=pathlib.Path(__file__).resolve().parent/'frozen'
rows=[]
def blank():
    return dict(admitted=True,refused_at=-1,reason='',tokens=[],diagnostics=[],decoded=[],decoded_bytes=[],decoded_paths=[],decoded_globs=[])
def literal(text,tag,payload=None,field=None):return (text,tag,payload,field)
def assemble(id,parts):
    actual=blank();start=0;source=''
    for lexeme,tag,payload,field in parts:
        source+=lexeme;end=start+len(lexeme.encode())
        if tag is not None:actual['tokens'].append(dict(tag=tag,keyword=-1,start=start,end=end,lexeme=lexeme))
        if field is not None:actual[field].append(dict(start=start,**({'data':payload} if field=='decoded_bytes' else {'text':payload})))
        start=end
    actual['tokens'].append(dict(tag=53,keyword=-1,start=start,end=start,lexeme=''))
    rows.append(dict(id=id,source=source,want=actual))
def refusal(id,prefix,body,reason):
    actual=blank();actual.update(admitted=False,refused_at=len(prefix.encode()),reason=reason)
    rows.append(dict(id=id,source=prefix+body,want=actual))
def unfinished(id,leading,body,code):
    # leading segments are known valid; unterminated trailing source emits no token.
    assemble(id,leading);r=rows[-1];start=len(r['source'].encode());end=start+len(body.encode());r['source']+=body
    r['want']['tokens'][-1].update(start=end,end=end)
    r['want']['diagnostics'].append(dict(code=code,start=start,end=end))
space=literal(' ',None); tab=literal('\t',None); newline=literal('\n',15)
wide=literal('r"雪😀"',6)
starts=[('empty',[]),('space',[space]),('tab',[tab]),('ident',[literal('x',0),space]),('unicode-raw',[wide,space]),('line',[literal('# 雪',14),newline]),('prior-byte',[literal('b"x"',12,[120],'decoded_bytes'),space])]
lits=[
 ('byte-empty',literal('b""',12,[],'decoded_bytes')),
 ('byte-ascii',literal('b"abc"',12,[97,98,99],'decoded_bytes')),
 ('byte-utf8',literal('b"雪😀"',12,list('雪😀'.encode()),'decoded_bytes')),
 ('byte-escaped',literal('b"\\x00\\xff\\n"',12,[0,255,10],'decoded_bytes')),
 ('byte-triple',literal('b"""\n雪\n"""',12,list('\n雪\n'.encode()),'decoded_bytes')),
 ('path-empty',literal('p""',7,'','decoded_paths')),
 ('path-spelling',literal('p"a/../雪"',7,'a/../雪','decoded_paths')),
 ('path-unicode-escape',literal('p"\\u{96ea}/x"',7,'雪/x','decoded_paths')),
 ('path-nul',literal('p"a\\0b"',7,'a\0b','decoded_paths')),
 ('path-triple',literal('p"""\n雪\n"""',7,'\n雪\n','decoded_paths')),
 ('glob-empty',literal('g""',8,'','decoded_globs')),
 ('glob-spelling',literal('g"雪/**/x?"',8,'雪/**/x?','decoded_globs')),
 ('glob-escaped',literal('g"a\\$x"',8,'a$x','decoded_globs')),
 ('glob-triple',literal('g"""\n雪*\n"""',8,'\n雪*\n','decoded_globs')),
 ('raw-r',literal('r"b\\q g$x"',6)),
 ('raw-e',literal('e"p$x"',9)),
 ('raw-rx',literal('rx"g.*"',13)),
 ('ordinary',literal('"b雪g"',6,'b雪g','decoded')),
 ('ordinary-nul',literal('"\\0"',6,'\0','decoded')),
 ('ordinary-escaped',literal('"p\\$x"',6,'p$x','decoded')),
 ('identifier-b',literal('b',0)),('identifier-p',literal('p',0)),('identifier-g',literal('g',0)),
 ('identifier-bp',literal('bp',0)),('identifier-B',literal('B',0)),('identifier-pg',literal('pg',0)),
]
for (scope,parts),(name,token) in itertools.product(starts,lits):
    assemble(scope+'-'+name,parts+[token])
for i,a in enumerate(lits[:14]):
    for b in lits[:14]:
        if a[0]!=b[0]:assemble('adjacent-'+a[0]+'-'+b[0],[a[1],b[1]])
for parent in ['b','p','g']:
    assemble('split-'+parent,[literal(parent,0),space,literal('"x"',6,'x','decoded')])
    assemble('bare-'+parent,[literal(parent,0)])
    for name,parts in starts:
        unfinished(name+'-'+parent+'-unterminated',parts,parent+'"x','lex.unterminated-bytes' if parent=='b' else 'lex.unterminated-string')
        unfinished(name+'-'+parent+'-open',parts,parent+'"','lex.unterminated-bytes' if parent=='b' else 'lex.unterminated-string')
refusals=[('invalid-byte','b"\\q"','bytes-invalid-escape'),('byte-unicode-escape','b"\\u{41}"','bytes-invalid-escape'),('invalid-path','p"\\q"','path-invalid-escape-or-utf8'),('invalid-glob','g"\\q"','glob-invalid-escape-or-utf8'),('path-interpolation','p"$x"','path-interpolation'),('glob-interpolation','g"$x"','glob-interpolation-mask'),('ordinary-interpolation','"$x"','ordinary-interpolation'),('ordinary-invalid','"\\q"','ordinary-invalid-escape-or-utf8'),('format-quote','f"x"','quote'),('format-path','fp"x"','quote'),('nul','\0','unexpected-byte'),('nonascii-start','雪','unexpected-byte')]
for (name,parts),(rid,body,reason) in itertools.product(starts,refusals):refusal(name+'-'+rid,''.join(x[0] for x in parts),body,reason)
assemble('empty-source',[])
assemble('comment-prefixes',[literal('# b"x" p"x" g"x"',14)])
assert len(set(x['id'] for x in rows))==len(rows)
assert {x['want']['tokens'][0]['tag'] for x in rows if x['want']['tokens']} >= {0,6,7,8,9,12,13,14,53}
(R/'direct-lex.json').write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':'))+'\n')
# Pure independent byte-prefix oracle: ordinary UTF8 byte slice, not the
# candidate's tested branch guard. Include all offsets including interiors,
# EOF, negative and extreme Int, direct matching/mismatching literal forms.
sources=['','b','p','g','b"','p"','g"','b"x"','p"x"','g"x"','r"x"','e"x"','rx"x"','"x"','bp"','B"','p\0','\0g"','雪b"','é p"','😀g"','x雪p"\0','b"p"g"','雪']
prows=[]
for text,word in itertools.product(sources,['b"','p"','g"']):
    a=text.encode();b=word.encode()
    for off in sorted(set(range(len(a)+1))|{-2,-1,len(a)+1,-(1<<63),(1<<63)-1}):
        want=0<=off<=len(a)-len(b) and a[off:off+len(b)]==b
        prows.append(dict(id='direct-prefix-'+str(len(prows)),source=text,offset=off,suffix=word,want=want))
(R/'direct-prefix.json').write_text(json.dumps(prows,ensure_ascii=False,separators=(',',':'))+'\n')
print('lex rows',len(rows),'admitted',sum(x['want']['admitted'] for x in rows),'refusals',sum(not x['want']['admitted'] for x in rows),'diagnostic rows',sum(bool(x['want']['diagnostics']) for x in rows),'prefix rows',len(prows),'true',sum(x['want'] for x in prows))
