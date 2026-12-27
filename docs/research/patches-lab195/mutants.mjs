// Frozen deliberate wrong-model source edits, separate from the normal core count.
import fs from 'node:fs';
const edits={
 'capture-cancel':["const result=pending??f.reason;","const result=pending??f.reason; if(name==='child'&&result.kind==='cancel'){record('capture','child');captures.push(result);}"],
 'reopen-replay':["record('replay',1);", "record('replay',1);record('close','child',1);"],
 'cancel-global':['Boolean(policy&2)','true'],
 'forget-first':['if(!pending)pending=','if(true)pending='],
 'fifo-close':["filter(([,o])=>o.name===name).reverse();","filter(([,o])=>o.name===name);"],
 'lose-payload':["record('replay',2);finish(f,saved);","record('replay',2);finish(f,saved.kind==='outcome'?{...saved,payload:0}:saved);"],
 'reclassify-mid-close':['const reason=f.reason;','const reason=pending??f.reason;'],
 'skip-masked-close':["pulse(name+'.during.close'+o.n);","pulse(name+'.during.close'+o.n);if(pending)f.closeOrder=[];"]
};
const original=fs.readFileSync(new URL('./ledger.mjs',import.meta.url),'utf8');
export const mutants={};
for(const [name,[a,b]] of Object.entries(edits)){
  if(original.split(a).length!==2)throw Error('mutation selector not unique: '+name);
  const text=original.replace(a,b);
  mutants[name]=(await import('data:text/javascript;base64,'+Buffer.from(text).toString('base64'))).ledger;
}
