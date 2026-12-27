from pathlib import Path
base=Path('v6/base.mjs').read_text(); inf=Path('v6/inferred.mjs').read_text()
def replace(s,a,b):
 assert s.count(a)==1, (a[:60],s.count(a));return s.replace(a,b)
old='''      while(!this.peek("}")) { const label=this.label();this.take("(");const name=this.id();this.take(")");this.take("=>");const value=this.block();this.eat(";");arms.push({label,name,value}); }'''
new='''      while(!this.peek("}")) {
        const labels=[this.label()];while(this.eat(","))labels.push(this.label());
        this.take("(");let name=this.id(),witness=null;
        if(labels.length>1){this.take(",");witness=name;name=this.id();}
        this.take(")");this.take("=>");const value=this.block();this.eat(";");arms.push({labels,name,witness,value});
      }'''
base=replace(base,old,new)
anchor='class Checker {'
helper='''// A shared body consumes exactly a closed explicit group, with one invariant payload type.
// The qualified label witness is ordinary display Text; only static raise syntax transfers.
export function handlerPayload(checker,bodyRow,arm,pos,concise=false){
  let type;
  for(const name of arm.labels){
    const decl=checker.labels.get(name);
    if(!decl)fail("T_UNKNOWN_LABEL","unknown outcome"+(concise?"":" "+name),pos);
    if(!bodyRow.may(name))fail("T_UNUSED_ARM","outcome absent"+(concise?"":" "+name),pos);
    if(type&&!same(type,decl.type))fail("T_GROUP_PAYLOAD","group payload types differ",pos);
    type=decl.type;
  }
  return type;
}
'''
base=replace(base,anchor,helper+anchor)
old='''        const a=this.expr(e.body,env);uniq(e.arms.map(x=>x.label),e.pos,"T_DUP_ARM");
        let type=a.type,row=a.row.minus(e.arms.map(x=>x.label));
        if(this.mode==="dropTail")row=new Row(row.labels);
        for(const arm of e.arms){
          const label=this.labels.get(arm.label);if(!label)fail("T_UNKNOWN_LABEL","unknown outcome "+arm.label,e.pos);
          if(!a.row.may(arm.label))fail("T_UNUSED_ARM","outcome absent "+arm.label,e.pos);
          const scope=new Map(env);this.binding(scope,arm.name,label.type,e.pos);
          const b=this.expr(arm.value,scope);type=join(type,b.type,arm.value.pos);markRowPos(e.pos);row=row.union(a.row.guard(arm.label,b.row));
        }'''
new='''        const a=this.expr(e.body,env),labels=e.arms.flatMap(x=>x.labels);uniq(labels,e.pos,"T_DUP_ARM");
        let type=a.type,row=a.row.minus(labels);
        if(this.mode==="dropTail")row=new Row(row.labels);
        for(const arm of e.arms){
          const payload=handlerPayload(this,a.row,arm,e.pos);
          const scope=new Map(env);if(arm.witness!==null)this.binding(scope,arm.witness,TEXT,e.pos);this.binding(scope,arm.name,payload,e.pos);
          const b=this.expr(arm.value,scope);type=join(type,b.type,arm.value.pos);markRowPos(e.pos);
          for(const label of arm.labels)row=row.union(a.row.guard(label,b.row));
        }'''
base=replace(base,old,new)
old='''        const arm=e.arms.find(a=>a.label===r.label)??(this.mode==="swallowAll"?e.arms[0]:null);
        if(!arm)return r;const scope=new Map(env);scope.set(arm.name,r.payload);return this.expr(arm.value,scope);'''
new='''        const arm=e.arms.find(a=>a.labels.includes(r.label))??(this.mode==="swallowAll"?e.arms[0]:null);
        if(!arm)return r;const scope=new Map(env);if(arm.witness!==null)scope.set(arm.witness,r.label);scope.set(arm.name,r.payload);return this.expr(arm.value,scope);'''
base=replace(base,old,new)
inf=replace(inf,'resetRowUniverse,markRowPos} from "./base.mjs"','resetRowUniverse,markRowPos,handlerPayload} from "./base.mjs"')
old='''        const a=this.expr(e.body,env);uniq(e.arms.map(x=>x.label),e.pos,"T_DUP_ARM");
        let type=a.type,row=a.row.minus(e.arms.map(x=>x.label));
        if(this.mode==="dropTail")row=new Row(row.labels);
        for(const arm of e.arms){
          const label=this.labels.get(arm.label);if(!label)fail("T_UNKNOWN_LABEL","unknown outcome",e.pos);
          if(!a.row.may(arm.label))fail("T_UNUSED_ARM","outcome absent",e.pos);
          const scope=new Map(env);this.binding(scope,arm.name,label.type,e.pos);
          const b=this.expr(arm.value,scope);type=join(type,b.type,arm.value.pos,this.mode);markRowPos(e.pos);row=row.union(a.row.guard(arm.label,b.row));
        }'''
new='''        const a=this.expr(e.body,env),labels=e.arms.flatMap(x=>x.labels);uniq(labels,e.pos,"T_DUP_ARM");
        let type=a.type,row=a.row.minus(labels);
        if(this.mode==="dropTail")row=new Row(row.labels);
        for(const arm of e.arms){
          const payload=handlerPayload(this,a.row,arm,e.pos,true);
          const scope=new Map(env);if(arm.witness!==null)this.binding(scope,arm.witness,TEXT,e.pos);this.binding(scope,arm.name,payload,e.pos);
          const b=this.expr(arm.value,scope);type=join(type,b.type,arm.value.pos,this.mode);markRowPos(e.pos);
          for(const label of arm.labels)row=row.union(a.row.guard(label,b.row));
        }'''
inf=replace(inf,old,new)
Path('candidate/base.mjs').write_text(base);Path('candidate/inferred.mjs').write_text(inf)
