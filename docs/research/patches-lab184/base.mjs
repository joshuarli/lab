// LAB119: pure educational interpreter; no host services or source execution.
// Language evaluation returns immutable data plus a synthetic note trace.
class Diagnostic extends Error {
  constructor(code, message, pos = 0) { super(message); this.code = code; this.pos = pos; }
}
const fail = (code, message, pos) => { throw new Diagnostic(code, message, pos); };
const compare = (a,b) => a<b?-1:a>b?1:0;
const order = (xs) => [...xs].sort(compare);
const copySet = (xs) => new Set(xs);
const prim = (name) => ({ tag: "prim", name });
const INT = prim("Int"), TEXT = prim("Text"), BOOL = prim("Bool"), UNIT = prim("Unit");
const NEVER = { tag: "never" };
const listType = (item) => ({ tag: "list", item });
const recType = (fields) => ({ tag: "record", fields: new Map([...fields].sort(([a], [b]) => compare(a,b))) });
const fnType = (params, result, row) => ({ tag: "fn", params, result, row });
const capturedType=(item,row)=>({tag:"captured",item,row});

// Positive finite DNF per exact label; atom identity includes original input label.
const atom=(variable,label)=>variable+"\0"+label;
const splitAtom=a=>{const i=a.indexOf("\0");return {variable:a.slice(0,i),label:a.slice(i+1)};};
const emptyMetrics=()=>({rows:0,normalizations:0,inputTerms:0,peakTerms:0,peakAtoms:0,andPairs:0,subsumptionChecks:0,substitutions:0,guardCalls:0,capRefusals:0,inclusionChecks:0});
let universe=[],rowMode="normal",metrics=emptyMetrics(),rowPos=0;
export function markRowPos(pos){rowPos=pos;}
const MAX_TERMS=64,MAX_ATOMS=16,MAX_PAIRS=4096;
function cap(reason){
  metrics.capRefusals++;
  if(rowMode==="unsafeCap")return [];
  fail("I_ROW_COMPLEXITY",reason,rowPos);
}
function canonical(terms){
  metrics.normalizations++;metrics.inputTerms+=terms.length;
  const unique=new Map();
  for(const t of terms){
    const xs=order(new Set(t));unique.set(JSON.stringify(xs),xs);
  }
  const candidates=[...unique.values()].sort((a,b)=>a.length-b.length||compare(JSON.stringify(a),JSON.stringify(b)));
  const result=[];
  for(const t of candidates){
    const set=new Set(t);let dominated=false;
    for(const p of result){ metrics.subsumptionChecks++;if(p.every(v=>set.has(v))){dominated=true;break;} }
    if(!dominated){if(t.length>MAX_ATOMS)return cap("row conjunction exceeds 16 canonical atoms");result.push(t);}
    if(result.length>MAX_TERMS)return cap("row disjunction exceeds 64 canonical terms");
  }
  metrics.peakTerms=Math.max(metrics.peakTerms,result.length);
  for(const t of result)metrics.peakAtoms=Math.max(metrics.peakAtoms,t.length);
  return result;
}
function conjunct(a,b){
  if(!a.length||!b.length)return [];
  const pairs=a.length*b.length;metrics.andPairs+=pairs;
  if(pairs>MAX_PAIRS)return cap("row conjunction exceeds 4096 candidate pairs");
  return canonical(a.flatMap(p=>b.map(q=>[...p,...q])));
}
export const rowMetrics=()=>({...metrics,universe:universe.length});
export function resetRowUniverse(ast,mode="normal"){
  universe=order(new Set(ast.filter(d=>d.tag==="outcome").map(d=>d.name)));
  rowMode=mode;metrics=emptyMetrics();rowPos=0;
}
class Row {
  constructor(labels=[],tails=new Map(),formula=null){
    metrics.rows++;
    this.formula=new Map();
    for(const l of universe){
      if(formula){const t=formula.get(l);if(t?.length)this.formula.set(l,canonical(t));continue;}
      const terms=[...tails].filter(([,mask])=>!mask.has(l)).map(([v])=>[atom(v,l)]);
      if([...labels].includes(l))terms.push([]);
      if(terms.length)this.formula.set(l,canonical(terms));
    }
  }
  static from(formula){return new Row([],new Map(),formula);}
  static empty(){return new Row();}
  static literal(label){return new Row([label]);}
  static variable(name){return new Row([],new Map([[name,new Set()]]));}
  at(l){return this.formula.get(l)??[];}
  get labels(){return new Set(universe.filter(l=>this.at(l).some(t=>t.length===0)));}
  variables(){const out=new Set();for(const ts of this.formula.values())for(const term of ts)for(const a of term)out.add(splitAtom(a).variable);return out;}
  get tails(){
    const masks=new Map();
    for(const v of this.variables()){
      masks.set(v,new Set(universe.filter(l=>!this.at(l).some(t=>t.length===1&&t[0]===atom(v,l)))));
    }
    return masks;
  }
  bareVariable(){
    for(const v of this.variables())if(universe.every(l=>this.at(l).length===1&&this.at(l)[0].length===1&&this.at(l)[0][0]===atom(v,l)))return v;
    return null;
  }
  union(other){
    return Row.from(new Map(universe.map(l=>[l,[...this.at(l),...other.at(l)]])));
  }
  minus(labels){
    const removed=new Set(labels);
    return Row.from(new Map(universe.filter(l=>!removed.has(l)).map(l=>[l,this.at(l)])));
  }
  guard(label,arm){
    metrics.guardCalls++;
    if(rowMode==="dropGuard")return arm;
    const selected=rowMode==="wrongGuard"?universe.find(x=>x!==label)??label:label;
    const condition=this.at(selected);
    return Row.from(new Map(universe.map(l=>[l,rowMode==="unionGuard"?[...condition,...arm.at(l)]:conjunct(condition,arm.at(l))])));
  }
  subst(mapping){
    metrics.substitutions++;
    const out=new Map();
    for(const l of universe){
      let result=[];
      for(const term of this.at(l)){
        let product=[[]];
        for(const a of term){
          const v=splitAtom(a),replacement=mapping.get(v.variable);
          product=conjunct(product,replacement?replacement.at(rowMode==="wrongSubstitution"?l:v.label):[[a]]);
        }
        result=canonical([...result,...product]);
      }
      if(result.length)out.set(l,result);
    }
    return Row.from(out);
  }
  may(label){return this.at(label).length!==0;}
  empty(){return this.formula.size===0;}
  includedIn(other){
    for(const l of universe)for(const t of this.at(l)){
      const atoms=new Set(t);let admitted=false;
      for(const u of other.at(l)){metrics.inclusionChecks++;if(u.every(a=>atoms.has(a))){admitted=true;break;}}
      if(!admitted)return false;
    }
    return true;
  }
  closedSubset(other){return this.variables().size===0&&other.variables().size===0&&[...this.labels].every(l=>other.labels.has(l));}
  view(){
    const labels=this.labels;
    const tails=[...this.tails].sort(([a],[b])=>compare(a,b)).filter(([v])=>universe.some(l=>this.at(l).some(t=>t.length===1&&t[0]===atom(v,l))))
      .map(([v,mask])=>({variable:v,except:order([...mask].filter(l=>!labels.has(l)))}));
    const conditions=[];
    for(const l of universe){
      const extras=this.at(l).filter(t=>t.length>0&&!(t.length===1&&splitAtom(t[0]).label===l));
      if(extras.length)conditions.push({label:l,terms:extras.map(t=>t.map(splitAtom))});
    }
    return conditions.length?{labels:order(labels),tails,conditions}:{labels:order(labels),tails};
  }
  key(){return JSON.stringify([...this.formula]);}
}
const merge = (...rows) => rows.reduce((x, y) => x.union(y), Row.empty());

function tokenize(source) {
  const ts = []; let i = 0;
  const punct = new Set(["{", "}", "(", ")", "[", "]", ",", ":", ";", "=", ".", "#", "!", "<", ">", "+", "-", "*"]);
  while (i < source.length) {
    if (/\s/.test(source[i])) { i++; continue; }
    if (source.slice(i, i + 2) === "//") { while (i < source.length && source[i] !== "\n") i++; continue; }
    const pos = i, rest = source.slice(i);
    const pair = rest.slice(0,2);
    if (["->", "=>", "==", "!=", "<=", ">=", "&&", "||"].includes(pair)) { ts.push({kind:pair,pos}); i+=2; continue; }
    const id = /^[A-Za-z_][A-Za-z0-9_]*/.exec(rest);
    if (id) { ts.push({kind:"id",value:id[0],pos}); i+=id[0].length; continue; }
    const num = /^(0|[1-9][0-9]*)/.exec(rest);
    if (num) { ts.push({kind:"int",value:BigInt(num[0]),pos}); i+=num[0].length; continue; }
    if (source[i] === '"') {
      const str = /^"(?:[^"\\\n\r]|\\.)*"/.exec(rest);
      if (!str) fail("P_STRING","invalid string",pos);
      let v;
      try { v = JSON.parse(str[0]); } catch { fail("P_STRING","invalid string escape",pos); }
      ts.push({kind:"text",value:v,pos}); i+=str[0].length; continue;
    }
    if (punct.has(source[i])) { ts.push({kind:source[i],pos}); i++; continue; }
    fail("P_TOKEN","unexpected character",pos);
  }
  ts.push({kind:"eof",pos:source.length}); return ts;
}
const keywords = new Set(["type","outcome","fn","fun","if","else","let","case","with","raise","ensure","on","always","true","false","unit","empty"]);
const builtins = new Set(["map","fold","append","len","note","capture","resume"]);
class Parser {
  constructor(source,arm="selector") { this.t=tokenize(source); this.i=0; this.arm=arm; }
  peek(k) { const t=this.t[this.i]; return t.kind===k || (t.kind==="id" && t.value===k); }
  take(k) { if(!this.peek(k)) fail("P_EXPECT","expected "+k,this.t[this.i].pos); return this.t[this.i++]; }
  eat(k) { if(this.peek(k)) return this.t[this.i++]; return null; }
  id() { const t=this.take("id"); if(keywords.has(t.value)) fail("P_NAME","reserved name "+t.value,t.pos); return t.value; }
  label() { const pos=this.t[this.i].pos, parts=[this.id()]; while(this.eat(".")) parts.push(this.id()); if(parts.length<2) fail("P_LABEL","outcome label must be qualified",pos); return parts.join("."); }
  seq(end, parse) {
    const out=[]; if(!this.peek(end)) { do { out.push(parse()); } while(this.eat(",")&&!this.peek(end)); } this.take(end); return out;
  }
  type() {
    const pos=this.t[this.i].pos;
    if(this.eat("Captured")) {
      this.take("[");const item=this.type();this.take(",");this.take("!");this.take("{");
      const labels=this.seq("}",()=>{let key=this.id();while(this.eat("."))key+="."+this.id();return key;});this.take("]");return {tag:"capturedSyntax",item,labels,pos};
    }
    if(this.eat("[")) { const item=this.type(); this.take("]"); return {tag:"list",item,pos}; }
    if(this.eat("{")) { return {tag:"recSyntax",fields:this.seq("}",()=>{const name=this.id();this.take(":");return [name,this.type()];}),pos}; }
    if(this.eat("(")) {
      const params=this.seq(")",()=>this.type()); this.take("->"); const result=this.type(); this.take("!"); this.take("{");
      const row=this.seq("}",()=>{const token=this.id();let v=token;while(this.eat("."))v+="."+this.id();return v;});
      return {tag:"fnSyntax",params,result,row,pos};
    }
    return {tag:"name",name:this.id(),pos};
  }
  params() { this.take("("); return this.seq(")",()=>{const name=this.id();const type=this.eat(":")?this.type():null;return {name,type};}); }
  block() {
    const pos=this.take("{").pos, lets=[];
    while(this.eat("let")) { const name=this.id();this.take("=");const value=this.expr();this.take(";");lets.push({name,value}); }
    const value=this.expr();this.eat(";");this.take("}");return {tag:"block",lets,value,pos};
  }
  program() {
    const ds=[];
    while(!this.peek("eof")) {
      const pos=this.t[this.i].pos;
      if(this.eat("type")) { const name=this.id();this.take("=");const type=this.type();this.take(";");ds.push({tag:"alias",name,type,pos}); }
      else if(this.eat("outcome")) {
        const name=this.label(),type=this.type();this.take(";");ds.push({tag:"outcome",name,type,pos});
      } else if(this.eat("fn")) {
        const name=this.id(), vars=this.eat("<")?this.seq(">",()=>this.id()):[];
        const params=this.params();const result=this.eat("->")?this.type():null;const body=this.block();this.eat(";");
        ds.push({tag:"fn",name,vars,params,result,body,pos});
      } else fail("P_DECL","expected type, outcome, or fn",pos);
    }
    return ds;
  }
  primary() {
    const pos=this.t[this.i].pos;
    if(this.eat("if")) { const cond=this.expr();const yes=this.block();this.take("else");return {tag:"if",cond,yes,no:this.block(),pos}; }
    if(this.eat("raise")) { const label=this.label();this.take("(");const value=this.expr();this.take(")");return {tag:"raise",label,value,pos}; }
    if(this.eat("case")) {
      const body=this.expr();this.take("with");this.take("{");const arms=[];let success=null,otherwise=false;
      while(!this.peek("}")){
        if(this.eat("otherwise")){if(otherwise)fail("T_DUP_ARM","duplicate otherwise",pos);otherwise=true;this.take(";");continue;}
        const normal=this.peek("success")&&this.t[this.i+1].kind==="(";
        const label=normal?(this.take("success"),null):this.label();
        this.take("(");const name=this.id();this.take(")");this.take("=>");const value=this.block();this.eat(";");
        if(normal){if(success)fail("T_DUP_ARM","duplicate success",pos);success={name,value};}else arms.push({label,name,value});
      }
      this.take("}");if(!success)fail("T_CASE_SUCCESS","case requires success arm",pos);
      return {tag:"case",body,success,arms,otherwise,pos};
    }
    if(this.eat("ensure")) {
      const body=this.block();let selected=null,labels=[];
      if(this.eat("on")){
        if(this.arm==="core")fail("P_SELECTOR_UNSUPPORTED","core uses exact handle and always",pos);
        do { labels.push(this.label()); } while(this.eat(","));
        selected=this.block();
      }
      this.take("always");return {tag:"ensure",body,labels,selected,always:this.block(),pos};
    }
    if(this.eat("fun")) { const params=this.params();const result=this.eat("->")?this.type():null;return {tag:"lambda",params,result,body:this.block(),pos}; }
    if(this.eat("empty")) { this.take("<");const type=this.type();this.take(">");return {tag:"empty",type,pos}; }
    if(this.eat("#")) { this.take("{");return {tag:"record",fields:this.seq("}",()=>{const name=this.id();this.take(":");return [name,this.expr()];}),pos}; }
    if(this.eat("[")) return {tag:"list",items:this.seq("]",()=>this.expr()),pos};
    if(this.eat("(")) { const value=this.expr();this.take(")");return value; }
    if(this.peek("{"))return this.block();
    if(this.eat("true"))return {tag:"literal",type:"Bool",value:true,pos};
    if(this.eat("false"))return {tag:"literal",type:"Bool",value:false,pos};
    if(this.eat("unit"))return {tag:"literal",type:"Unit",value:null,pos};
    if(this.peek("int"))return {tag:"literal",type:"Int",value:this.take("int").value,pos};
    if(this.peek("text"))return {tag:"literal",type:"Text",value:this.take("text").value,pos};
    if(this.peek("id"))return {tag:"var",name:this.id(),pos};
    fail("P_EXPR","expected expression",pos);
  }
  unary() {
    const op=this.eat("!")??this.eat("-");
    if(op)return {tag:"unary",op:op.kind,value:this.unary(),pos:op.pos};
    let e=this.primary();
    while(true) {
      if(this.eat("("))e={tag:"call",callee:e,args:this.seq(")",()=>this.expr()),pos:e.pos};
      else if(this.eat("."))e={tag:"field",value:e,name:this.id(),pos:e.pos};
      else break;
    }
    return e;
  }
  expr(min=0) {
    const precedence={"||":1,"&&":2,"==":3,"!=":3,"<":4,"<=":4,">":4,">=":4,"+":5,"-":5,"*":6};
    let left=this.unary();
    while(true) {
      const t=this.t[this.i], p=precedence[t.kind]??-1;if(p<min)break;
      this.i++;left={tag:"bin",op:t.kind,left,right:this.expr(p+1),pos:t.pos};
    }
    return left;
  }
}
const showType = t => {
  if(t.tag==="never")return "Never";if(t.tag==="prim")return t.name;
  if(t.tag==="list")return "["+showType(t.item)+"]";
  if(t.tag==="captured")return "Captured["+showType(t.item)+",!"+t.row.key()+"]";
  if(t.tag==="record")return "{"+[...t.fields].map(([k,v])=>k+":"+showType(v)).join(",")+"}";
  if(t.tag==="fn")return "("+t.params.map(showType).join(",")+")->"+showType(t.result)+"!"+t.row.key();
  throw new Error("unknown type");
};
const same = (a,b) => showType(a)===showType(b);
const isFirst = t => t.tag==="prim" || ((t.tag==="list"||t.tag==="captured")&&isFirst(t.item)) || (t.tag==="record"&&[...t.fields.values()].every(isFirst));
const assertType = (got,want,pos) => {if(got.tag!=="never"&&!same(got,want))fail("T_TYPE","expected "+showType(want)+", got "+showType(got),pos);};
const join = (a,b,pos) => {if(a.tag==="never")return b;if(b.tag==="never")return a;assertType(b,a,pos);return a;};
const checked = (type,row=Row.empty()) => ({type,row});
const uniq = (names,pos,code="T_DUPLICATE") => {if(new Set(names).size!==names.length)fail(code,"duplicate name",pos);};

class Checker {
  constructor(mode="normal") { this.mode=mode;this.types=new Map([["Int",INT],["Text",TEXT],["Bool",BOOL],["Unit",UNIT]]);this.labels=new Map();this.fns=new Map(); }
  resolve(t,vars=new Map()) {
    if(t.tag==="name"){const out=this.types.get(t.name);if(!out)fail("T_UNKNOWN_TYPE","unknown type "+t.name,t.pos);return out;}
    if(t.tag==="capturedSyntax"){
      const item=this.resolve(t.item,vars);if(!isFirst(item))fail("T_FIRST_ORDER","captured item must be first-order",t.pos);
      uniq(t.labels,t.pos,"T_DUP_ROW");
      const bare=t.labels.filter(l=>!l.includes("."));
      if(bare.length){
        if(t.labels.length!==1)fail("T_CAPTURE_ROW_SHAPE","captured row must be closed or bare variable",t.pos);
        if(!vars.has(bare[0]))fail("T_CAPTURE_ROW_VAR","unknown captured row variable "+bare[0],t.pos);
        return capturedType(item,Row.variable(vars.get(bare[0])));
      }
      for(const l of t.labels)if(!this.labels.has(l))fail("T_UNKNOWN_LABEL","unknown captured outcome "+l,t.pos);
      return capturedType(item,new Row(t.labels));
    }
    if(t.tag==="list"){const item=this.resolve(t.item,vars);if(!isFirst(item))fail("T_FIRST_ORDER","list item not first-order",t.pos);return listType(item);}
    if(t.tag==="recSyntax"){
      uniq(t.fields.map(([k])=>k),t.pos);const fs=t.fields.map(([k,v])=>[k,this.resolve(v,vars)]);
      if(!fs.every(([,x])=>isFirst(x)))fail("T_FIRST_ORDER","record field not first-order",t.pos);return recType(fs);
    }
    if(t.tag==="fnSyntax"){
      const params=t.params.map(x=>this.resolve(x,vars)),result=this.resolve(t.result,vars);
      if(!params.every(isFirst)||!isFirst(result))fail("T_CALLBACK_SHAPE","callback is first-order",t.pos);
      uniq(t.row,t.pos,"T_DUP_ROW");
      if(t.row.some(v=>!v.includes("."))&&t.row.length!==1)fail("T_ROW_SHAPE","callback row must be closed or bare variable",t.pos);
      let row=Row.empty();
      for(const k of t.row){if(k.includes(".")){if(!this.labels.has(k))fail("T_UNKNOWN_LABEL","unknown outcome "+k,t.pos);row=row.union(Row.literal(k));}
        else {if(!vars.has(k))fail("T_ROW_VAR","unbound row variable "+k,t.pos);row=row.union(Row.variable(vars.get(k)));}}
      if(row.tails.size > 0&&(row.labels.size!==0||row.tails.size!==1))fail("T_ROW_SHAPE","callback row must be closed or a bare variable",t.pos);
      return fnType(params,result,row);
    }
    throw new Error("unknown parsed type");
  }
  binding(env,name,t,pos) { if(builtins.has(name)||env.has(name)||this.fns.has(name))fail("T_BINDING","duplicate or reserved binding "+name,pos);env.set(name,t); }
  declaration(d) {
    if(d.tag==="alias"){
      if(d.name==="Captured"||this.types.has(d.name)||this.fns.has(d.name)||builtins.has(d.name))fail("T_DUPLICATE","duplicate type "+d.name,d.pos);
      const type=this.resolve(d.type);if(!isFirst(type))fail("T_FIRST_ORDER","alias must be first-order",d.pos);this.types.set(d.name,type);return;
    }
    if(d.tag==="outcome"){
      if(this.labels.has(d.name))fail("T_DUP_LABEL","duplicate outcome "+d.name,d.pos);
      const type=this.resolve(d.type);if(!isFirst(type))fail("T_FIRST_ORDER","payload must be first-order",d.pos);
      this.labels.set(d.name,{type});return;
    }
    if(this.fns.has(d.name)||this.types.has(d.name)||builtins.has(d.name))fail("T_DUPLICATE","duplicate function "+d.name,d.pos);
    uniq(d.vars,d.pos,"T_DUP_ROW");uniq(d.params.map(x=>x.name),d.pos);
    const vars=new Map(d.vars.map(v=>[v,d.name+"/"+v]));
    const params=d.params.map(p=>this.resolve(p.type,vars)),ret=this.resolve(d.result,vars);
    if(!isFirst(ret))fail("T_FIRST_ORDER","function return must be first-order",d.pos);
    for(const v of vars.values())if(!params.some(p=>p.tag==="fn"&&p.row.tails.has(v)))fail("T_ROW_UNBOUND","row variable not determined by callback "+v,d.pos);
    const env=new Map();d.params.forEach((p,i)=>this.binding(env,p.name,params[i],d.pos));
    const body=this.expr(d.body,env);
    assertType(body.type,ret,d.pos);
    this.fns.set(d.name,{name:d.name,vars:[...vars.values()],type:fnType(params,ret,body.row),def:d});
  }
  callbackMatch(actual,formal,subs,formalVars,pos) {
    if(actual.tag==="never")return;
    if(formal.tag!=="fn"){assertType(actual,formal,pos);return;}
    if(actual.tag!=="fn"||actual.params.length!==formal.params.length||!actual.params.every((x,i)=>same(x,formal.params[i]))||!same(actual.result,formal.result))
      fail("T_CALLBACK_TYPE","callback ordinary type mismatch",pos);
    const v=[...formal.row.tails.keys()][0];
    if(v&&formalVars.has(v)){
      subs.set(v,(subs.get(v)??Row.empty()).union(actual.row));return;
    }
    if(!actual.row.closedSubset(formal.row)&&actual.row.key()!==formal.row.key())fail("T_CALLBACK_ROW","callback outcome row not admitted",pos);
  }
  call(t,args,env){
    const as=args.map(a=>this.expr(a,env));
    let row=merge(...as.map(x=>x.row));
    if(t.tag==="var"&&builtins.has(t.name)){
      const n=t.name, arity={len:1,note:1,append:2,map:2,fold:3,capture:1,resume:1}[n];if(as.length!==arity)fail("T_ARITY","expected "+arity+" arguments",t.pos);
      if(n==="note"){assertType(as[0].type,TEXT,t.pos);return checked(UNIT,row);}
      if(n==="capture"){
        const f=as[0].type;if(f.tag!=="fn"||f.params.length!==0)fail("T_CAPTURE_THUNK","capture requires zero-argument thunk",t.pos);
        if(f.row.variables().size)fail("T_CAPTURE_OPEN_ROW","captured row must be closed",t.pos);
        return checked(capturedType(f.result,f.row),row);
      }
      if(n==="resume"){
        const c=as[0].type;if(c.tag!=="captured")fail("T_CAPTURE_TYPE","resume requires Captured value",t.pos);
        return checked(c.item,row.union(c.row));
      }
      if(as[0].type.tag!=="list")fail("T_LIST","expected list",t.pos);
      const item=as[0].type.item;
      if(n==="len")return checked(INT,row);
      if(n==="append"){assertType(as[1].type,item,t.pos);return checked(listType(item),row);}
      const f=as[as.length-1].type;
      if(f.tag!=="fn")fail("T_CALLBACK_TYPE","expected callback",t.pos);
      if(n==="map"){
        if(f.params.length!==1||!same(f.params[0],item))fail("T_CALLBACK_TYPE","map callback argument mismatch",t.pos);
        return checked(listType(f.result),row.union(f.row));
      }
      const acc=as[1].type;
      if(f.params.length!==2||!same(f.params[0],acc)||!same(f.params[1],item)||!same(f.result,acc))fail("T_CALLBACK_TYPE","fold callback type mismatch",t.pos);
      return checked(acc,row.union(f.row));
    }
    const decl=t.tag==="var"&&!env.has(t.name)?this.fns.get(t.name):null;
    let f,formalVars=new Set();
    if(decl){f=decl.type;formalVars=new Set(decl.vars);}
    else {const ce=this.expr(t,env);row=ce.row.union(row);f=ce.type;}
    if(f.tag!=="fn")fail("T_NOT_CALLABLE","value is not callable",t.pos);
    if(f.params.length!==as.length)fail("T_ARITY","expected "+f.params.length+" arguments",t.pos);
    const subs=new Map();
    as.forEach((a,i)=>this.callbackMatch(a.type,f.params[i],subs,formalVars,args[i].pos));
    for(const v of formalVars)if(!subs.has(v))fail("T_ROW_UNRESOLVED","callback row unresolved "+v,t.pos);
    return checked(f.result,row.union(f.row.subst(subs)));
  }
  expr(e,env) {
    markRowPos(e.pos);
    switch(e.tag){
      case "literal":return checked(this.types.get(e.type));
      case "var":{
        if(env.has(e.name))return checked(env.get(e.name));
        const f=this.fns.get(e.name);if(f){if(f.vars.length)fail("T_POLYMORPHIC_VALUE","generic function needs direct call",e.pos);return checked(f.type);}
        fail("T_NAME","unknown name "+e.name,e.pos);break;
      }
      case "empty":{const type=this.resolve(e.type);if(!isFirst(type))fail("T_FIRST_ORDER","empty item must be first-order",e.pos);return checked(listType(type));}
      case "list":{
        if(!e.items.length)fail("T_EMPTY_LIST","use empty<Type>",e.pos);
        let type=NEVER,row=Row.empty();
        for(const x of e.items){const a=this.expr(x,env);type=join(type,a.type,x.pos);row=row.union(a.row);}
        if(!isFirst(type))fail("T_FIRST_ORDER","list element type not determined first-order",e.pos);return checked(listType(type),row);
      }
      case "record":{
        uniq(e.fields.map(([k])=>k),e.pos);let row=Row.empty();const fs=[];
        for(const [k,x] of e.fields){const a=this.expr(x,env);if(!isFirst(a.type))fail("T_FIRST_ORDER","record field must be first-order",x.pos);fs.push([k,a.type]);row=row.union(a.row);}
        return checked(recType(fs),row);
      }
      case "field":{const a=this.expr(e.value,env);if(a.type.tag!=="record"||!a.type.fields.has(e.name))fail("T_FIELD","unknown record field "+e.name,e.pos);return checked(a.type.fields.get(e.name),a.row);}
      case "block":{
        const scope=new Map(env);let row=Row.empty();
        for(const l of e.lets){const a=this.expr(l.value,scope);if(a.type.tag==="never")fail("T_DEAD_BINDING","binding has no successful value",l.value.pos);this.binding(scope,l.name,a.type,l.value.pos);row=row.union(a.row);}
        const a=this.expr(e.value,scope);return checked(a.type,row.union(a.row));
      }
      case "if":{
        const c=this.expr(e.cond,env);assertType(c.type,BOOL,e.cond.pos);const a=this.expr(e.yes,env),b=this.expr(e.no,env);
        return checked(join(a.type,b.type,e.pos),merge(c.row,a.row,b.row));
      }
      case "raise":{
        const label=this.labels.get(e.label);if(!label)fail("T_UNKNOWN_LABEL","unknown outcome "+e.label,e.pos);
        const a=this.expr(e.value,env);assertType(a.type,label.type,e.value.pos);return checked(NEVER,a.row.union(Row.literal(e.label)));
      }
      case "case":{
        const acquisition=this.expr(e.body,env),a=acquisition.type;
        if(a.tag!=="captured")fail("T_CASE_TYPE","case requires Captured",e.pos);
        uniq(e.arms.map(x=>x.label),e.pos,"T_DUP_ARM");
        const residual=a.row.minus(e.arms.map(x=>x.label));
        if(!e.otherwise&&!residual.empty())fail("T_CASE_RESIDUAL","unhandled captured labels require otherwise",e.pos);
        const successScope=new Map(env);this.binding(successScope,e.success.name,a.item,e.pos);
        const success=this.expr(e.success.value,successScope);
        let type=success.type,row=merge(acquisition.row,success.row,residual);
        for(const arm of e.arms){
          const label=this.labels.get(arm.label);if(!label)fail("T_UNKNOWN_LABEL","unknown outcome",e.pos);
          if(!a.row.may(arm.label))fail("T_UNUSED_ARM","outcome absent",e.pos);
          const scope=new Map(env);this.binding(scope,arm.name,label.type,e.pos);
          const b=this.expr(arm.value,scope);type=join(type,b.type,arm.value.pos);
          markRowPos(e.pos);row=row.union(a.row.guard(arm.label,b.row));
        }
        return checked(type,row);
      }
      case "ensure":{
        const a=this.expr(e.body,env);
        validateSelector(this,a.row,e);
        for(const cleanup of [e.selected,e.always].filter(Boolean)){
          const c=this.expr(cleanup,env);assertType(c.type,UNIT,cleanup.pos);
          if(!c.row.empty())fail("T_CLEANUP_ROW","cleanup must have empty outcome row",cleanup.pos);
        }
        return this.mode==="subtractSelector"?checked(a.type,a.row.minus(e.labels)):a;
      }
      case "lambda":{
        uniq(e.params.map(x=>x.name),e.pos);
        const ps=e.params.map(p=>this.resolve(p.type)),ret=this.resolve(e.result);
        if(!ps.every(isFirst)||!isFirst(ret))fail("T_CALLBACK_SHAPE","lambda must be first-order",e.pos);
        const scope=new Map(env);e.params.forEach((p,i)=>this.binding(scope,p.name,ps[i],e.pos));
        const a=this.expr(e.body,scope);assertType(a.type,ret,e.pos);return checked(fnType(ps,ret,a.row));
      }
      case "call":return this.call(e.callee,e.args,env);
      case "unary":{const a=this.expr(e.value,env),t=e.op==="!"?BOOL:INT;assertType(a.type,t,e.pos);return checked(t,a.row);}
      case "bin":{
        const a=this.expr(e.left,env), b=this.expr(e.right,env),row=a.row.union(b.row);
        if(["==","!="].includes(e.op)){if(!isFirst(a.type)&&a.type.tag!=="never")fail("T_COMPARE","not comparable",e.pos);join(a.type,b.type,e.pos);return checked(BOOL,row);}
        if(["&&","||"].includes(e.op)){assertType(a.type,BOOL,e.pos);assertType(b.type,BOOL,e.pos);return checked(BOOL,row);}
        if(e.op==="+"&&(same(a.type,TEXT)||same(b.type,TEXT))){assertType(a.type,TEXT,e.pos);assertType(b.type,TEXT,e.pos);return checked(TEXT,row);}
        assertType(a.type,INT,e.pos);assertType(b.type,INT,e.pos);return checked(["<","<=",">",">="].includes(e.op)?BOOL:INT,row);
      }
      default:throw new Error("unknown expression "+e.tag);
    }
  }
}
const ok=value=>({tag:"ok",value});
const raised=(label,payload)=>({tag:"outcome",label,payload});
const isOk=r=>r.tag==="ok";
const eqValue=(a,b)=>{
  if(a===b)return true;
  if(a?.captured===true&&b?.captured===true){
    const x=a.saved,y=b.saved;return x.tag===y.tag&&(x.tag==="ok"?eqValue(x.value,y.value):x.label===y.label&&eqValue(x.payload,y.payload));
  }
  if(Array.isArray(a)&&Array.isArray(b))return a.length===b.length&&a.every((x,i)=>eqValue(x,b[i]));
  if(a instanceof Map&&b instanceof Map)return a.size===b.size&&[...a].every(([k,v])=>b.has(k)&&eqValue(v,b.get(k)));
  return false;
};
class Evaluator {
  constructor(checker,mode){this.checker=checker;this.trace=[];this.mode=mode;}
  sequence(nodes,env) {
    const values=[];let first=null;
    for(const node of nodes){const r=this.expr(node,env);if(!isOk(r)){if(first===null)first=r;if(this.mode!=="eagerLater")return r;}else values.push(r.value);}
    return first??ok(values);
  }
  invoke(f,args) {
    const env=new Map(f.env??[]);f.params.forEach((p,i)=>env.set(p.name,args[i]));
    return this.expr(f.body,env);
  }
  call(e,env){
    const b=e.callee.tag==="var"&&builtins.has(e.callee.name)?e.callee.name:null;
    let f=null;
    if(!b){
      const c=this.expr(e.callee,env);if(!isOk(c))return c;f=c.value;
    }
    const a=this.sequence(e.args,env);if(!isOk(a))return a;
    const v=a.value;
    if(!b)return this.invoke(f,v);
    if(b==="note"){this.trace.push(v[0]);return ok(null);}
    if(b==="capture"){
      const saved=this.invoke(v[0],[]);
      if(this.mode==="eagerCapture"&&!isOk(saved))return saved;
      if(this.mode==="captureTwice")this.invoke(v[0],[]);
      let value=saved;
      if(!isOk(saved)&&this.mode==="malformedPayload")value=raised(saved.label,null);
      if(!isOk(saved)&&this.mode==="losePayload"){
        const p=saved.payload;
        const wrong=Array.isArray(p)?[]:p instanceof Map?new Map([...p].map(([k,v])=>[k,k==="key"?"corrupted":v])):p;
        value=raised(saved.label,wrong);
      }
      return ok({captured:true,saved:value});
    }
    if(b==="resume")return this.mode==="resumeAsData"?ok(v[0]):v[0].saved;
    if(b==="len")return ok(BigInt(v[0].length));
    if(b==="append")return ok([...v[0],v[1]]);
    if(b==="map"){const out=[];for(const item of v[0]){const r=this.invoke(v[1],[item]);if(!isOk(r))return r;out.push(r.value);}return ok(out);}
    let acc=v[1];for(const item of v[0]){const r=this.invoke(v[2],[acc,item]);if(!isOk(r))return r;acc=r.value;}return ok(acc);
  }
  expr(e,env) {
    switch(e.tag){
      case "literal":return ok(e.value);
      case "var":if(env.has(e.name))return ok(env.get(e.name));return ok(this.checker.fns.get(e.name).def);
      case "empty":return ok([]);
      case "list":return this.sequence(e.items,env);
      case "record":{const r=this.sequence(e.fields.map(([,x])=>x),env);if(!isOk(r))return r;return ok(new Map(e.fields.map(([k],i)=>[k,r.value[i]])));}
      case "field":{const r=this.expr(e.value,env);return isOk(r)?ok(r.value.get(e.name)):r;}
      case "block":{const scope=new Map(env);for(const l of e.lets){const r=this.expr(l.value,scope);if(!isOk(r))return r;scope.set(l.name,r.value);}return this.expr(e.value,scope);}
      case "if":{const r=this.expr(e.cond,env);return isOk(r)?this.expr(r.value?e.yes:e.no,env):r;}
      case "raise":{const r=this.expr(e.value,env);return isOk(r)?raised(e.label,r.value):r;}
      case "case":{
        const acquisition=this.expr(e.body,env);if(!isOk(acquisition))return acquisition;
        if(this.mode==="caseTwice")this.expr(e.body,env);
        const r=acquisition.value.saved;
        if(isOk(r)){
          if(this.mode==="skipSuccess")return r;
          const scope=new Map(env);scope.set(e.success.name,r.value);return this.expr(e.success.value,scope);
        }
        const arm=e.arms.find(a=>a.label===r.label)??(this.mode==="wrongOtherwise"?e.arms[0]:null);
        if(!arm){if(!e.otherwise)throw new Error("checked case residual invariant");return r;}
        const scope=new Map(env);scope.set(arm.name,r.payload);return this.expr(arm.value,scope);
      }
      case "ensure":{
        const cleanup=c=>{const value=this.expr(c,new Map(env));if(!isOk(value)||value.value!==null)throw new Error("checked cleanup invariant");};
        if(this.mode==="alwaysBeforeBody")cleanup(e.always);
        const r=this.expr(e.body,env);
        const selected=!isOk(r)&&(e.labels.includes(r.label)||this.mode==="wrongSelector");
        if(this.mode==="cleanupOrder")cleanup(e.always);
        if(selected&&e.selected)cleanup(e.selected);
        if(this.mode!=="cleanupOrder"&&this.mode!=="alwaysBeforeBody")cleanup(e.always);
        return r;
      }
      case "lambda":return ok({...e,env:new Map(env)});
      case "call":return this.call(e,env);
      case "unary":{const r=this.expr(e.value,env);return isOk(r)?ok(e.op==="!"?!r.value:-r.value):r;}
      case "bin":{
        const a=this.expr(e.left,env);if(!isOk(a)){if(this.mode==="eagerLater")this.expr(e.right,env);return a;}
        if(e.op==="&&"&&!a.value)return ok(false);if(e.op==="||"&&a.value)return ok(true);
        const b=this.expr(e.right,env);if(!isOk(b))return b;const x=a.value,y=b.value;
        switch(e.op){case "==":return ok(eqValue(x,y));case "!=":return ok(!eqValue(x,y));case "+":return ok(x+y);case "-":return ok(x-y);case "*":return ok(x*y);case "<":return ok(x<y);case "<=":return ok(x<=y);case ">":return ok(x>y);case ">=":return ok(x>=y);case "&&":case "||":return ok(y);}
        throw new Error("unknown operator");
      }
      default:throw new Error("unknown expression");
    }
  }
}
const render=v=>{
  if(v?.captured===true){
    const s=v.saved;return {kind:"captured",result:isOk(s)?{kind:"success",value:render(s.value)}:{kind:"outcome",label:s.label,payload:render(s.payload)}};
  }
  if(typeof v==="bigint")return v.toString();
  if(Array.isArray(v))return v.map(render);
  if(v instanceof Map)return Object.fromEntries([...v].sort(([a],[b])=>compare(a,b)).map(([k,x])=>[k,render(x)]));
  if(v===null||typeof v==="boolean"||typeof v==="string")return v;
  throw new Error("non-first-order result");
};
const diagnostics=(e,source)=>{
  if(!(e instanceof Diagnostic))throw e;
  const before=source.slice(0,e.pos),line=before.split("\n").length,col=e.pos-before.lastIndexOf("\n");
  return {ok:false,diagnostic:{code:e.code,message:e.message,line,column:col}};
};
export function analyze(source, mode="normal",arm="selector") {
  try {
    const ast=new Parser(source,arm).program();resetRowUniverse(ast,mode);const c=new Checker(mode);for(const d of ast)c.declaration(d);
    return {ok:true,signatures:Object.fromEntries([...c.fns].map(([n,f])=>[n,{result:showType(f.type.result),row:f.type.row.view()}]))};
  } catch(e){return diagnostics(e,source);}
}
export function run(source, entry="main", mode="normal",arm="selector") {
  try {
    const ast=new Parser(source,arm).program();resetRowUniverse(ast,mode);const c=new Checker(mode);for(const d of ast)c.declaration(d);
    const f=c.fns.get(entry);
    if(!f||f.vars.length||f.type.params.length)fail("T_ENTRY","entry must be declared monomorphic with no args",0);
    const vm=new Evaluator(c,mode),r=vm.invoke(f.def,[]);
    const result=isOk(r)?{kind:"success",value:render(r.value)}:
      {kind:"outcome",label:r.label,payload:render(r.payload)};
    return {ok:true,result,row:f.type.row.view(),trace:vm.trace};
  }catch(e){return diagnostics(e,source);}
}

export {Row,merge,Parser,Checker,Evaluator,Diagnostic,diagnostics,fail,checked,uniq,fnType,listType,recType,capturedType,INT,TEXT,BOOL,UNIT,NEVER,showType,isFirst,render,isOk,builtins};

export function validateSelector(checker,bodyRow,e){
  uniq(e.labels,e.pos,"T_DUP_SELECTOR");
  for(const label of e.labels){
    if(!checker.labels.has(label))fail("T_UNKNOWN_LABEL","unknown cleanup outcome "+label,e.pos);
    if(!bodyRow.may(label))fail("T_UNUSED_SELECTOR","cleanup outcome absent "+label,e.pos);
  }
}
