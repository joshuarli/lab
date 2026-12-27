// Independent finite specification of static conservative callback contribution
// and actual selected terminal. It does not invoke parser or evaluator.
export function oracle(c){
 const row=new Set(); if(c.f&4)row.add('E.C');
 if(c.f&3){if(c.g&1)row.add('E.R');if(c.g&2)row.add('E.S');}
 const trace=['f'];let result={kind:'success',value:'ordinary'};
 if(c.n===3&&(c.f&4))result={kind:'outcome',label:'E.C',payload:'73'};
 else if((c.n===1&&(c.f&1))||(c.n===2&&(c.f&2))){
   const label=c.n===1?'E.A':'E.B',p=c.n===1?'alpha':'beta';trace.push('route:'+label,'g:'+label);
   if(c.n===1&&(c.g&1))result={kind:'outcome',label:'E.R',payload:label+':'+p};
   else if(c.n===2&&(c.g&2))result={kind:'outcome',label:'E.S',payload:'89'};
   else result={kind:'success',value:label+':'+p};
 }
 if(c.mode==='collected')result={kind:'success',value:{kind:'captured',result}};
 return {ok:true,result,row:{labels:c.mode==='collected'?[]:[...row].sort(),tails:[]},trace};
}
