// Deterministic fictional fixtures; no inputs from real systems.
const fixtures=[];
const keys=["a","b","c","d"];
for(let mask=0;mask<64;mask++)for(let variant=0;variant<4;variant++){
 let bit=0;const jobs=keys.map((key,i)=>{
  const needs=[];for(let j=0;j<i;j++){if(mask&(1<<bit))needs.push(keys[j]);bit++;}
  const current=(variant===0||i%2===0)?1:0;
  const target=variant===3&&i===2?99:1;
  const hold=variant===2&&i===1;
  return {key,needs,current,target,hold};
 });
 if((mask+variant)%3===1)jobs.reverse();
 fixtures.push({id:"dag"+mask+"-"+variant,policy:(mask+variant)%2===1,jobs});
}
const j=(key,needs=[],current=0,target=1,hold=false)=>({key,needs,current,target,hold});
const special=(id,jobs,policy=false)=>fixtures.push({id,jobs,policy});
special("empty",[]);
special("chain10",Array.from({length:10},(_,i)=>j("j"+i,i?["j"+(i-1)]:[],i%2,1)).reverse());
special("diamond",[j("d",["b","c"]),j("a"),j("c",["a"]),j("b",["a"]),j("e",["d"])]);
special("wide-10",Array.from({length:10},(_,i)=>j("w"+i,i>=5?["w0","w1","w2","w3","w4"]:[],0,1)));
special("held-chain",[j("c",["b"]),j("b",["a"]),j("a",[],0,1,true)],true);
special("two-stop",[j("b",[],0,99),j("a",[],0,99),j("c")]);
special("held-stop-policy",[j("a",[],0,1,true),j("b",[],0,99)],true);
special("blocked-stop",[j("a",[],0,1,true),j("b",["a"],0,99),j("c",["b"])]);
special("duplicate",[j("a"),j("b"),j("a",[],0,-1)]);
special("negative",[j("x",[],0,-2),j("z",["absent"])]);
special("self",[j("a",["a"]),j("b")]);
special("missing",[j("a",["z","a"])]);
special("duplicate-dependency",[j("a"),j("b",["a","a"])]);
special("cycle",[j("a",["b"]),j("b",["a"])]);
special("disconnected-cycle",[j("free"),j("c",["d"]),j("d",["c"]),j("after",["c"])]);
special("priority-negative-before-dep",[j("a",["a","z"],0,-3),j("b")]);
special("priority-duplicate-before-negative",[j("x",[],0,-2),j("x")]);
special("priority-dep-order",[j("a",["z","a","z"])]);
special("current-held",[j("a",[],1,1,true),j("b",["a"],1,1)],true);
special("stop-current",[j("a",[],99,99),j("b",["a"],0,1)]);
export {fixtures};
