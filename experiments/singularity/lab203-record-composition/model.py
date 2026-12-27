#!/usr/bin/env python3
"""Detached finite source-fragment semantics, not a production XSH checker.
No external actions, code eval, host writes, or native compiler. Syntax is
an existing tiny XSH expression subset. Two independently inferred row
variables are constrained at call sites; ordered literal spread is separate.
"""
from dataclasses import dataclass
import re,json
from pathlib import Path

class Refusal(Exception):
    def __init__(self,code): self.code=code;super().__init__(code)

# AST is tuple tagged. Whitespace only; all tokens must be consumed.
TOKEN=re.compile(r'\s*(\.\.\.|[A-Za-z_][A-Za-z0-9_]*|-?(?:0|[1-9][0-9]*)|"(?:[^"\\]|\\.)*"|[{}(),.:])')
class Parser:
    def __init__(self,source):
        self.t=[];at=0
        while at<len(source):
            if source[at:].isspace():break
            m=TOKEN.match(source,at)
            if not m:raise Refusal('unsupported-syntax')
            self.t.append(m.group(1));at=m.end()
        self.i=0
    def peek(self):return self.t[self.i] if self.i<len(self.t) else None
    def need(self,w):
        if self.peek()!=w:raise Refusal('expected-'+w)
        self.i+=1
    def pop(self):
        w=self.peek()
        if w is None:raise Refusal('unexpected-end')
        self.i+=1;return w
    def ident(self):
        w=self.pop()
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',w):raise Refusal('expected-name')
        return w
    def csv(self,parse,close):
        vals=[]
        if self.peek()!=close:
            while True:
                vals.append(parse())
                if self.peek()!=',':break
                self.need(',')
                if self.peek()==close:break
        self.need(close);return tuple(vals)
    def entry(self):
        if self.peek()=='...':self.need('...');return ('spread',self.expr())
        key=self.ident();self.need(':');return ('field',key,self.expr())
    def expr(self):
        w=self.peek()
        if w=='{':self.need('{');out=('record',self.csv(self.entry,'}'))
        elif w in ('true','false','null'):self.pop();out=('literal',{'true':True,'false':False,'null':None}[w])
        elif w is not None and (w.startswith('"') or re.fullmatch(r'-?[0-9]+',w)):
            self.pop();out=('literal',json.loads(w))
        else:
            n=self.ident();out=('name',n)
            if self.peek()=='(':self.need('(');out=('call',n,self.csv(self.expr,')'))
        while self.peek()=='.':self.need('.');out=('field-get',out,self.ident())
        return out
    def parse(self):
        functions={}
        while self.peek() is not None:
            self.need('pure');name=self.ident();self.need('(');args=self.csv(self.ident,')');self.need('{');body=self.expr();self.need('}')
            if name in functions or len(set(args))!=len(args):raise Refusal('duplicate-binder')
            functions[name]=(args,body)
        return functions

# Structural facts. Exactness is provenance of a full value shape, not a
# nominal name, lower-bound schema, absent field or branch-intersection.
@dataclass(frozen=True)
class Row:
    fields: tuple
    exact: bool
    def mapping(self):return dict(self.fields)
    def get(self,key):
        try:return self.mapping()[key]
        except KeyError:raise Refusal('unknown-field') from None

def row(fields,exact=True):
    assert len(fields)==len(set(fields));return Row(tuple(sorted(fields.items())),exact)
def type_of(value):
    if type(value) is bool:return 'Bool'
    if type(value) is int:return 'Int'
    if type(value) is str:return 'Str'
    if type(value) is float:return 'Float'
    if value is None:return 'Null'
    if type(value) is dict:return row({k:type_of(v) for k,v in value.items()})
    if type(value) is list:
        ts=[type_of(x) for x in value]
        # Opaque list element domain if heterogeneous; no Any field traversal.
        return ('List',ts[0] if ts and all(x==ts[0] for x in ts) else 'Any')
    raise Refusal('unsupported-value')
def serialize(t):
    if isinstance(t,Row):return {'exact':t.exact,'fields':{k:serialize(v) for k,v in t.fields}}
    if isinstance(t,tuple):return [serialize(x) for x in t]
    return t

def width(actual,visible):
    if not isinstance(actual,Row):raise Refusal('not-record')
    known=actual.mapping()
    if any(k not in known or known[k]!=ty for k,ty in visible.items()):raise Refusal('width-mismatch')
    return row(dict(visible),False)
def branch_join(left,right):
    # Same exact shape on both sides preserves that exact shape. Otherwise
    # retain only known equal fields; hidden branch extras cannot prove absence.
    if left==right:return left
    a,b=left.mapping(),right.mapping()
    return row({k:v for k,v in a.items() if k in b and b[k]==v},False)
def require_row(t):
    if not isinstance(t,Row):raise Refusal('not-record')
    return t

def disjoint_shape(left,right):
    left,right=require_row(left),require_row(right)
    if not left.exact or not right.exact:raise Refusal('exact-row-unproved')
    a,b=left.mapping(),right.mapping()
    if set(a)&set(b):raise Refusal('row-overlap')
    return row(a|b)

def ordered_shape(entries):
    # Retain final-known fields and pending earlier names which a lower-bound
    # spread may overwrite. A later explicit/named write clears pending.
    fields={};unknown=set();exact=True;saw=False
    for kind,key,t in entries:
        if kind=='spread':
            x=require_row(t);m=x.mapping();saw=True
            if not x.exact:unknown.update(set(fields)-set(m));exact=False
            for k,v in m.items():fields[k]=v;unknown.discard(k)
        else:
            if key in fields and not saw:raise Refusal('duplicate-field')
            fields[key]=t;unknown.discard(key)
    if unknown:raise Refusal('spread-hides-field')
    return row(fields,exact)

# Symbolic type terms are generated by traversing the parsed function body;
# no source fixture field list is special cased. v(index) is fresh per
# untyped binder. Calls substitute independently and propagate constraints.
def v(i):return ('var',i)
def subst(t,args):
    if isinstance(t,tuple):
        if t[0]=='var':return args[t[1]]
        if t[0]=='sym-record':return ('sym-record',tuple((k,subst(x,args)) for k,x in t[1]))
        if t[0]=='ordered':return ('ordered',tuple((k,n,subst(x,args)) for k,n,x in t[1]))
        if t[0]=='project':return ('project',subst(t[1],args),t[2])
        return (t[0],*(subst(x,args) for x in t[1:]))
    return t

def static_exact(t):
    if isinstance(t,Row):return t.exact
    return isinstance(t,tuple) and t[0]=='sym-record'

def simplify_constraints(constraints):
    out=[]
    for c in constraints:
        if c not in out:out.append(c)
    return tuple(out)

@dataclass(frozen=True)
class Scheme:
    parameters: tuple
    result: object
    constraints: tuple

def infer_functions(functions):
    schemes={};visiting=set()
    def infer_fn(name):
        if name in schemes:return schemes[name]
        if name in visiting or name not in functions:raise Refusal('unknown-or-recursive-call')
        visiting.add(name);params,body=functions[name];env={p:v(i) for i,p in enumerate(params)};constraints=[]
        def infer_expr(e):
            tag=e[0]
            if tag=='literal':return type_of(e[1])
            if tag=='name':
                if e[1] not in env:raise Refusal('unknown-name')
                return env[e[1]]
            if tag=='field-get':
                receiver=infer_expr(e[1]);constraints.append(('has',receiver,e[2]));return ('project',receiver,e[2])
            if tag=='call':
                s=infer_fn(e[1]);xs=tuple(infer_expr(x) for x in e[2])
                if len(xs)!=len(s.parameters):raise Refusal('arity')
                for c in s.constraints:constraints.append(subst(c,xs))
                return subst(s.result,xs)
            if tag=='record':
                entries=[]
                for ent in e[1]:
                    if ent[0]=='spread':entries.append(('spread',None,infer_expr(ent[1])))
                    else:entries.append(('field',ent[1],infer_expr(ent[2])))
                if all(k=='field' for k,_,_ in entries):
                    if len({n for _,n,_ in entries})!=len(entries):raise Refusal('duplicate-field')
                    return ('sym-record',tuple(sorted((n,t) for _,n,t in entries)))
                # Explicitly narrower new path: two spread sources whose row
                # shape is not statically known become independent disjoint
                # constraints. Exact literal spreads remain ordered right-win.
                if len(entries)==2 and all(k=='spread' for k,_,_ in entries) and not all(static_exact(t) for _,_,t in entries):
                    a,b=(t for _,_,t in entries)
                    constraints.extend([('exact',a),('exact',b),('disjoint',a,b)])
                    return ('union',a,b)
                return ('ordered',tuple(entries))
            raise Refusal('unsupported-expression')
        result=infer_expr(body);out=Scheme(params,result,simplify_constraints(constraints));schemes[name]=out;visiting.remove(name);return out
    for name in functions:infer_fn(name)
    return schemes

def resolve(term,actual):
    if isinstance(term,(str,Row)):return term
    kind=term[0]
    if kind=='var':return actual[term[1]]
    if kind=='sym-record':return row({n:resolve(t,actual) for n,t in term[1]})
    if kind=='union':return disjoint_shape(resolve(term[1],actual),resolve(term[2],actual))
    if kind=='ordered':return ordered_shape([(k,n,resolve(x,actual)) for k,n,x in term[1]])
    if kind=='project':return require_row(resolve(term[1],actual)).get(term[2])
    raise Refusal('unknown-type-term')

def instantiate(scheme,actual):
    if len(actual)!=len(scheme.parameters):raise Refusal('arity')
    for c in scheme.constraints:
        if c[0]=='exact':
            if not require_row(resolve(c[1],actual)).exact:raise Refusal('exact-row-unproved')
        elif c[0]=='disjoint':disjoint_shape(resolve(c[1],actual),resolve(c[2],actual))
        elif c[0]=='has':require_row(resolve(c[1],actual)).get(c[2])
        else:raise Refusal('unknown-constraint')
    return resolve(scheme.result,actual)

# Value evaluation is a separate source-ordered operation. Full dynamic
# values preserve every field, even under lower-bound shape. No record
# authority or deployment follows from shape results.
def evaluate(functions,name,args):
    params,body=functions[name];env=dict(zip(params,args))
    if len(params)!=len(args):raise Refusal('arity')
    def expr(e):
        tag=e[0]
        if tag=='literal':return e[1]
        if tag=='name':return env[e[1]]
        if tag=='call':return evaluate(functions,e[1],[expr(x) for x in e[2]])
        if tag=='field-get':
            value=expr(e[1]);return value[e[2]]
        if tag=='record':
            r={}
            for ent in e[1]:
                if ent[0]=='spread':
                    other=expr(ent[1]);assert type(other) is dict
                    r.update(other)
                else:r[ent[1]]=expr(ent[2])
            return r
        raise Refusal('unsupported-expression')
    return expr(body)

def checked_call(functions,schemes,name,args,facts=None):
    actual=tuple(type_of(x) for x in args) if facts is None else tuple(facts)
    # Validate a caller-supplied test fact against each actual value without
    # stripping hidden fields. Structural schemas cannot fabricate evidence.
    for val,fact in zip(args,actual):
        t=type_of(val)
        if isinstance(fact,Row):
            if not isinstance(t,Row):raise Refusal('invalid-fact')
            if any(t.mapping().get(k)!=x for k,x in fact.fields):raise Refusal('invalid-fact')
            if fact.exact and t!=fact:raise Refusal('invalid-fact')
        elif t!=fact:raise Refusal('invalid-fact')
    result=instantiate(schemes[name],actual)
    value=evaluate(functions,name,args)
    # Exact static result is independently observed in evaluated value.
    # A lower bound may not assert absent fields.
    observed=type_of(value)
    if isinstance(result,Row):
        if not isinstance(observed,Row) or any(observed.mapping().get(k)!=t for k,t in result.fields):raise Refusal('value-type-mismatch')
        if result.exact and result!=observed:raise Refusal('value-type-mismatch')
    elif observed!=result:raise Refusal('value-type-mismatch')
    return result,value

def execute_spread_effects(items):
    """Finite value-order witness independent of shape solver. A failed
    operand records its event and stops, exposing no partial result."""
    trace=[];result={}
    for kind,name,event,value,error in items:
        trace.append(event)
        if error is not None:return {'trace':trace,'error':error,'result':None}
        if kind=='spread':result.update(value)
        else:result[name]=value
    return {'trace':trace,'error':None,'result':result}

def load():
    root=Path(__file__).resolve().parent
    functions=Parser((root/'frozen/composition.xsh').read_text()).parse()
    return functions,infer_functions(functions)
