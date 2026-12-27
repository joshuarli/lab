import {Row,merge,Parser,Checker,Evaluator,diagnostics,fail,checked,uniq,fnType,listType,recType,capturedType,INT,TEXT,BOOL,UNIT,NEVER,render,isOk,builtins,validateSelector,resetRowUniverse,markRowPos} from "./base.mjs";
const prune=t=>{if(t.tag==="var"&&t.link){t.link=prune(t.link);return t.link;}return t;};
const children=t=>{t=prune(t);if(t.tag==="list"||t.tag==="captured")return [t.item];if(t.tag==="record")return [...t.fields.values()];if(t.tag==="fn")return [...t.params,t.result];return [];};
const occurs=(v,t)=>prune(t)===v||children(t).some(x=>occurs(v,x));
function typeView(t,ids=new Map()){
  t=prune(t);
  if(t.tag==="var"){if(!ids.has(t))ids.set(t,"'"+String.fromCharCode(97+ids.size));return ids.get(t);}
  if(t.tag==="prim")return t.name;
  if(t.tag==="never")return "Never";
  if(t.tag==="list")return "["+typeView(t.item,ids)+"]";
  if(t.tag==="captured")return "Captured["+typeView(t.item,ids)+",!"+JSON.stringify(t.row.view())+"]";
  if(t.tag==="record")return "{"+[...t.fields].map(([k,v])=>k+":"+typeView(v,ids)).join(",")+"}";
  if(t.tag==="fn")return "("+t.params.map(v=>typeView(v,ids)).join(",")+")->"+typeView(t.result,ids)+"!"+JSON.stringify(t.row.view());
  throw Error("unknown type");
}
function first(t,pos){
  t=prune(t);if(t.tag==="var"){t.first=true;return;}
  if(t.tag==="fn"||t.tag==="never")fail("I_FIRST_ORDER","expected first-order type",pos);
  for(const ch of children(t))first(ch,pos);
}
function unify(a,b,pos){
  a=prune(a);b=prune(b);if(a===b||a.tag==="never"||b.tag==="never")return;
  if(a.tag==="var"||b.tag==="var"){
    if(b.tag==="var"&&a.tag!=="var")[a,b]=[b,a];
    if(occurs(a,b))fail("I_OCCURS","infinite type",pos);
    if(a.first)first(b,pos);
    a.link=b;return;
  }
  const mismatch=()=>fail("I_TYPE","cannot unify "+typeView(a)+" with "+typeView(b),pos);
  if(a.tag!==b.tag)mismatch();
  switch(a.tag){
    case "prim":if(a.name!==b.name)mismatch();break;
    case "list":unify(a.item,b.item,pos);break;
    case "captured":unify(a.item,b.item,pos);if(a.row.key()!==b.row.key())fail("I_CAPTURE_ROW","captured latent rows differ",pos);break;
    case "record":
      if(a.fields.size!==b.fields.size||[...a.fields.keys()].some(k=>!b.fields.has(k)))mismatch();
      for(const [k,v] of a.fields)unify(v,b.fields.get(k),pos);break;
    case "fn":
      if(a.params.length!==b.params.length)mismatch();
      a.params.forEach((v,i)=>unify(v,b.params[i],pos));unify(a.result,b.result,pos);
      if(a.row.key()!==b.row.key())fail("I_ROW_EQUAL","cannot unify differing callback rows",pos);
      break;
    default:mismatch();
  }
}
function join(a,b,pos,mode="normal"){
  a=prune(a);b=prune(b);if(a.tag==="never")return b;if(b.tag==="never")return a;
  if(a.tag==="captured"&&b.tag==="captured"){
    unify(a.item,b.item,pos);return capturedType(a.item,mode==="dropJoin"?a.row:a.row.union(b.row));
  }
  if(a.tag==="list"&&b.tag==="list")return listType(join(a.item,b.item,pos,mode));
  if(a.tag==="record"&&b.tag==="record"&&a.fields.size===b.fields.size&&[...a.fields.keys()].every(k=>b.fields.has(k)))
    return recType([...a.fields].map(([k,v])=>[k,join(v,b.fields.get(k),pos,mode)]));
  unify(a,b,pos);return prune(a);
}
function typeSubstitute(t,mapping){
  t=prune(t);
  if(t.tag==="captured")return capturedType(typeSubstitute(t.item,mapping),t.row.subst(mapping));
  if(t.tag==="list")return listType(typeSubstitute(t.item,mapping));
  if(t.tag==="record")return recType([...t.fields].map(([k,v])=>[k,typeSubstitute(v,mapping)]));
  return t;
}
function syntaxNames(t,name){
 if(!t)return false;
 if(t.tag==="capturedSyntax")return t.labels.includes(name)||syntaxNames(t.item,name);
 if(t.tag==="fnSyntax")return t.row.includes(name)||t.params.some(p=>syntaxNames(p,name))||syntaxNames(t.result,name);
 if(t.tag==="list")return syntaxNames(t.item,name);
 if(t.tag==="recSyntax")return t.fields.some(([,v])=>syntaxNames(v,name));
 return false;
}
function allVars(t,out=new Set()){t=prune(t);if(t.tag==="var")out.add(t);else for(const x of children(t))allVars(x,out);return out;}
function allRows(t,out=new Set()){t=prune(t);if(t.tag==="fn"||t.tag==="captured")for(const v of t.row.variables())out.add(v);for(const x of children(t))allRows(x,out);return out;}
class Inferred extends Checker{
  constructor(mode){super(mode);this.owner="";this.next=0;this.serial=0;this.declaredVars=new Map();}
  fresh(isFirst=false){return {tag:"var",id:this.serial++,first:isFirst,link:null};}
  rowVar(){return Row.variable(this.owner+"/r"+(++this.next));}
  annotation(t,vars,isFirst=false){return t===null?this.fresh(isFirst):this.resolve(t,vars);}
  callbackShape(t,pos){
    t=prune(t);
    if(t.tag!=="fn")fail("I_CALLBACK","expected callback",pos);
    for(const x of [...t.params,t.result])first(x,pos);
    return t;
  }
  instantiate(s){
    const mapping=new Map([...s.vars].map(v=>[v,this.fresh(v.first)]));
    const rmap=new Map([...s.rvars].map(v=>[v,Row.variable(this.owner+"/inst"+(++this.next))]));
    const go=t=>{t=prune(t);if(t.tag==="var")return mapping.get(t)??t;if(t.tag==="list")return listType(go(t.item));
      if(t.tag==="record")return recType([...t.fields].map(([k,v])=>[k,go(v)]));
      if(t.tag==="captured")return capturedType(go(t.item),t.row.subst(rmap));
      if(t.tag==="fn")return fnType(t.params.map(go),go(t.result),t.row.subst(rmap));return t;};
    const ty=go(s.type);
    return {type:ty,rvars:new Set([...rmap.values()].flatMap(x=>[...x.tails.keys()]))};
  }
  declaration(d){
    if(d.tag!=="fn")return super.declaration(d);
    if(this.fns.has(d.name)||this.types.has(d.name)||builtins.has(d.name))fail("T_DUPLICATE","duplicate function",d.pos);
    uniq(d.vars,d.pos,"T_DUP_ROW");uniq(d.params.map(x=>x.name),d.pos);
    this.owner=d.name;this.next=0;
    const declaredVars=new Map(d.vars.map(v=>[v,d.name+"/explicit/"+v]));this.declaredVars=declaredVars;
    const params=d.params.map(p=>this.annotation(p.type,declaredVars)),ret=this.annotation(d.result,declaredVars,true);
    for(const [name,v] of declaredVars)if(!d.params.some(p=>syntaxNames(p.type,name)))fail("T_ROW_UNBOUND","unbound declared row",d.pos);
    const env=new Map();d.params.forEach((p,i)=>this.binding(env,p.name,params[i],d.pos));
    const body=this.expr(d.body,env);unify(body.type,ret,d.pos);first(ret,d.pos);
    for(const p of params){if(prune(p).tag==="fn")this.callbackShape(p,d.pos);else first(p,d.pos);}
    const type=fnType(params,ret,body.row);
    const vars=allVars(type),rvars=allRows(type);
    // A symbolic tail not determined by a callback parameter is ambiguous.
    const inputRows=new Set(params.flatMap(p=>[...allRows(p)]));
    for(const v of rvars)if(!inputRows.has(v))fail("I_ROW_ESCAPE","row not determined by a callback parameter",d.pos);
    this.fns.set(d.name,{name:d.name,type,vars,rvars,def:d});
  }
  ensureCallback(t,arity,pos){
    t=prune(t);
    if(t.tag==="var"){
      const cb=fnType(Array.from({length:arity},()=>this.fresh(true)),this.fresh(true),this.rowVar());
      unify(t,cb,pos);return cb;
    }
    const cb=this.callbackShape(t,pos);
    if(cb.params.length!==arity)fail("T_ARITY","callback arity mismatch",pos);
    return cb;
  }
  matchOrdinary(actual,formal,subs,rowVars,pos){
    const rawFormal=formal;actual=prune(actual);formal=prune(formal);
    if(actual.tag==="never")return;
    // Inferred ordinary variables link exactly; no general subtyping.
    if(rawFormal.tag==="var"){unify(actual,formal,pos);first(formal,pos);return;}
    if(actual.tag==="var"&&["captured","list","record"].includes(formal.tag)){
      const replacements=new Map([...rowVars].map(v=>[v,this.rowVar()]));
      unify(actual,typeSubstitute(formal,replacements),pos);actual=prune(actual);
    }
    if(actual.tag==="captured"&&formal.tag==="captured"){
      unify(actual.item,formal.item,pos);
      const v=formal.row.bareVariable();
      if(v!==null&&rowVars.has(v)){subs.set(v,(subs.get(v)??Row.empty()).union(actual.row));return;}
      if(this.mode!=="unsafeNarrow"&&!actual.row.includedIn(formal.row))fail("T_CAPTURE_NARROW","actual captured row not included in bound",pos);
      return;
    }
    if(actual.tag==="list"&&formal.tag==="list"){this.matchOrdinary(actual.item,formal.item,subs,rowVars,pos);return;}
    if(actual.tag==="record"&&formal.tag==="record"&&actual.fields.size===formal.fields.size&&[...actual.fields.keys()].every(k=>formal.fields.has(k))){
      for(const [k,v] of actual.fields)this.matchOrdinary(v,formal.fields.get(k),subs,rowVars,pos);return;
    }
    unify(actual,formal,pos);first(formal,pos);
  }
  callbackMatch(actual,formal,subs,rowVars,pos){
    const resolved=prune(formal);actual=prune(actual);
    if(actual.tag==="never")return;
    if(resolved.tag!=="fn"){this.matchOrdinary(actual,formal,subs,rowVars,pos);return;}
    formal=resolved;
    actual=this.ensureCallback(actual,formal.params.length,pos);
    actual.params.forEach((p,i)=>unify(p,formal.params[i],pos));unify(actual.result,formal.result,pos);
    const v=formal.row.bareVariable();
    if(v!==null&&rowVars.has(v)){subs.set(v,(subs.get(v)??Row.empty()).union(actual.row));return;}
    if(!actual.row.closedSubset(formal.row)&&actual.row.key()!==formal.row.key())fail("T_CALLBACK_ROW","callback outcome row not admitted",pos);
  }
  lambda(e,env,context=[]){
    uniq(e.params.map(p=>p.name),e.pos);
    const ps=e.params.map((p,i)=>p.type===null&&context[i]?context[i]:this.annotation(p.type,this.declaredVars,true)),ret=this.annotation(e.result,this.declaredVars,true);
    const scope=new Map(env);e.params.forEach((p,i)=>this.binding(scope,p.name,ps[i],e.pos));
    const a=this.expr(e.body,scope);unify(a.type,ret,e.pos);for(const p of ps)first(p,e.pos);first(ret,e.pos);
    return checked(fnType(ps,ret,a.row));
  }
  call(e,env){
    const t=e.callee,as=[];
    for(let i=0;i<e.args.length;i++){
      const a=e.args[i];
      if(t.tag==="var"&&["map","fold"].includes(t.name)&&a.tag==="lambda"&&i===e.args.length-1&&i>0){
        const item=this.fresh(true);unify(as[0].type,listType(item),t.pos);
        const context=t.name==="map"?[item]:i===2?[as[1].type,item]:[];
        as.push(this.lambda(a,env,context));
      }else as.push(this.expr(a,env));
    }
    let row=merge(...as.map(x=>x.row));
    if(t.tag==="var"&&builtins.has(t.name)){
      const n=t.name,arity={len:1,note:1,append:2,map:2,fold:3,capture:1,resume:1}[n];
      if(as.length!==arity)fail("T_ARITY","expected "+arity,t.pos);
      if(n==="note"){unify(as[0].type,TEXT,t.pos);return checked(UNIT,row);}
      if(n==="capture"){
        const f=this.ensureCallback(as[0].type,0,t.pos);
        return checked(capturedType(f.result,f.row),row);
      }
      if(n==="resume"){
        let c=prune(as[0].type);if(c.tag==="var"){const shape=capturedType(this.fresh(true),this.rowVar());unify(c,shape,t.pos);c=shape;}
        if(c.tag!=="captured")fail("T_CAPTURE_TYPE","resume requires annotated or inferred Captured value",t.pos);
        return checked(c.item,this.mode==="dropLatent"?row:row.union(c.row));
      }
      const item=this.fresh(true);unify(as[0].type,listType(item),t.pos);
      if(n==="len")return checked(INT,row);
      if(n==="append"){return checked(listType(join(item,as[1].type,t.pos,this.mode)),row);}
      const f=this.ensureCallback(as[as.length-1].type,n==="map"?1:2,t.pos);
      if(n==="map"){this.matchOrdinary(item,f.params[0],new Map(),new Set(),t.pos);return checked(listType(f.result),row.union(f.row));}
      unify(f.params[0],as[1].type,t.pos);this.matchOrdinary(item,f.params[1],new Map(),new Set(),t.pos);unify(f.result,as[1].type,t.pos);
      return checked(as[1].type,row.union(f.row));
    }
    const d=t.tag==="var"&&!env.has(t.name)?this.fns.get(t.name):null;
    let cb,rv=new Set();
    if(d){const instance=this.instantiate(d);cb=instance.type;rv=instance.rvars;}
    else{const a=this.expr(t,env);row=row.union(a.row);cb=this.ensureCallback(a.type,as.length,t.pos);}
    if(cb.params.length!==as.length)fail("T_ARITY","wrong function arity",t.pos);
    const subs=new Map();
    as.forEach((a,i)=>this.callbackMatch(a.type,cb.params[i],subs,rv,e.args[i].pos));
    for(const v of rv)if(!subs.has(v))fail("I_ROW_UNRESOLVED","callback row unresolved",t.pos);
    markRowPos(e.pos);return checked(this.mode==="dropCaptureSubstitution"?cb.result:typeSubstitute(cb.result,subs),row.union(cb.row.subst(subs)));
  }
  expr(e,env){
    markRowPos(e.pos);
    switch(e.tag){
      case "literal":return checked(this.types.get(e.type));
      case "var":{
        if(env.has(e.name))return checked(env.get(e.name));
        const d=this.fns.get(e.name);if(!d)fail("T_NAME","unknown name "+e.name,e.pos);
        if(d.rvars.size)fail("T_POLYMORPHIC_VALUE","row-polymorphic function needs direct call",e.pos);
        return checked(this.instantiate(d).type);
      }
      case "empty":return checked(listType(this.resolve(e.type)));
      case "list":{
        if(!e.items.length)fail("T_EMPTY_LIST","use empty<Type>",e.pos);
        let t=this.fresh(true),row=Row.empty();
        for(const x of e.items){const a=this.expr(x,env);t=join(t,a.type,x.pos,this.mode);row=row.union(a.row);}
        first(t,e.pos);return checked(listType(t),row);
      }
      case "record":{
        uniq(e.fields.map(([k])=>k),e.pos);let row=Row.empty();const fs=[];
        for(const [k,x] of e.fields){const a=this.expr(x,env);first(a.type,x.pos);fs.push([k,a.type]);row=row.union(a.row);}
        return checked(recType(fs),row);
      }
      case "field":{
        const a=this.expr(e.value,env),t=prune(a.type);
        if(t.tag==="var")fail("I_FIELD_AMBIGUOUS","annotate record type before projection",e.pos);
        if(t.tag!=="record"||!t.fields.has(e.name))fail("T_FIELD","unknown record field",e.pos);
        return checked(t.fields.get(e.name),a.row);
      }
      case "block":{
        const scope=new Map(env);let row=Row.empty();
        for(const item of e.lets){const a=this.expr(item.value,scope);if(prune(a.type).tag==="never")fail("T_DEAD_BINDING","no successful value",item.value.pos);this.binding(scope,item.name,a.type,item.value.pos);row=row.union(a.row);}
        const a=this.expr(e.value,scope);return checked(a.type,row.union(a.row));
      }
      case "if":{
        const c=this.expr(e.cond,env);unify(c.type,BOOL,e.pos);
        const a=this.expr(e.yes,env),b=this.expr(e.no,env);return checked(join(a.type,b.type,e.pos,this.mode),merge(c.row,a.row,b.row));
      }
      case "raise":{
        const label=this.labels.get(e.label);if(!label)fail("T_UNKNOWN_LABEL","unknown outcome",e.pos);
        const a=this.expr(e.value,env);unify(a.type,label.type,e.pos);return checked(NEVER,a.row.union(Row.literal(e.label)));
      }
      case "case":{
        const acquisition=this.expr(e.body,env);let a=prune(acquisition.type);
        if(a.tag==="var"){const shape=capturedType(this.fresh(true),this.rowVar());unify(a,shape,e.pos);a=shape;}
        if(a.tag!=="captured")fail("T_CASE_TYPE","case requires Captured",e.pos);
        uniq(e.arms.map(x=>x.label),e.pos,"T_DUP_ARM");
        const residual=a.row.minus(e.arms.map(x=>x.label));
        if(!e.otherwise&&!residual.empty())fail("T_CASE_RESIDUAL","unhandled captured labels require otherwise",e.pos);
        const successScope=new Map(env);this.binding(successScope,e.success.name,a.item,e.pos);
        const success=this.expr(e.success.value,successScope);
        let type=success.type,row=merge(acquisition.row,success.row,this.mode==="dropResidual"?Row.empty():residual);
        for(const arm of e.arms){
          const label=this.labels.get(arm.label);if(!label)fail("T_UNKNOWN_LABEL","unknown outcome",e.pos);
          if(!a.row.may(arm.label))fail("T_UNUSED_ARM","outcome absent",e.pos);
          const scope=new Map(env);this.binding(scope,arm.name,label.type,e.pos);
          const b=this.expr(arm.value,scope);type=join(type,b.type,arm.value.pos,this.mode);markRowPos(e.pos);row=row.union(a.row.guard(arm.label,b.row));
        }
        return checked(type,row);
      }
      case "ensure":{
        const a=this.expr(e.body,env);
        validateSelector(this,a.row,e);
        for(const item of [e.selected,e.always].filter(Boolean)){
          const c=this.expr(item,env);unify(c.type,UNIT,item.pos);
          if(!c.row.empty())fail("T_CLEANUP_ROW","cleanup must have empty row",item.pos);
        }
        return this.mode==="subtractSelector"?checked(a.type,a.row.minus(e.labels)):a;
      }
      case "lambda":return this.lambda(e,env);
      case "call":return this.call(e,env);
      case "unary":{const a=this.expr(e.value,env),t=e.op==="!"?BOOL:INT;unify(a.type,t,e.pos);return checked(t,a.row);}
      case "bin":{
        const a=this.expr(e.left,env),b=this.expr(e.right,env),row=a.row.union(b.row);
        if(["==","!="].includes(e.op)){unify(a.type,b.type,e.pos);if(prune(a.type).tag!=="never")first(a.type,e.pos);if(prune(b.type).tag!=="never")first(b.type,e.pos);return checked(BOOL,row);}
        if(["&&","||"].includes(e.op)){unify(a.type,BOOL,e.pos);unify(b.type,BOOL,e.pos);return checked(BOOL,row);}
        const at=prune(a.type),bt=prune(b.type);
        if(e.op==="+"){
          const known=[at,bt].find(x=>x.tag==="prim"&&["Int","Text"].includes(x.name));
          if(!known&&[at,bt].some(t=>t.tag==="var"))fail("I_OVERLOAD_AMBIGUOUS","annotate one operand of +",e.pos);
          if(known){unify(at,known,e.pos);unify(bt,known,e.pos);return checked(known,row);}
        }
        unify(at,INT,e.pos);unify(bt,INT,e.pos);return checked(["<","<=",">",">="].includes(e.op)?BOOL:INT,row);
      }
      default:throw Error("unknown expression");
    }
  }
}
export function analyze(source,mode="normal",arm="selector"){
 try{
  const ast=new Parser(source,arm).program();resetRowUniverse(ast,mode);const c=new Inferred(mode);for(const d of ast)c.declaration(d);
  const signatures=Object.fromEntries([...c.fns].map(([name,s])=>{
    const ids=new Map(),params=s.type.params.map(t=>typeView(t,ids)),result=typeView(s.type.result,ids);
    return [name,{params,result,quantified:[...ids.values()],row:s.type.row.view()}];
  }));
  return {ok:true,signatures};
 }catch(e){return diagnostics(e,source);}
}
export function run(source,entry="main",mode="normal",arm="selector"){
 try{
  const ast=new Parser(source,arm).program();resetRowUniverse(ast,mode);const c=new Inferred(mode);for(const d of ast)c.declaration(d);
  const f=c.fns.get(entry);if(!f||f.type.params.length||f.rvars.size)fail("T_ENTRY","entry must be closed and no arguments",0);
  const vm=new Evaluator(c,mode),r=vm.invoke(f.def,[]);
  if(isOk(r)&&allVars(f.type.result).size)fail("I_AMBIGUOUS_ENTRY","entry successful value has unresolved type",0);
  const result=isOk(r)?{kind:"success",value:render(r.value)}:{kind:"outcome",label:r.label,payload:render(r.payload)};
  return {ok:true,result,row:f.type.row.view(),trace:vm.trace};
 }catch(e){return diagnostics(e,source);}
}
