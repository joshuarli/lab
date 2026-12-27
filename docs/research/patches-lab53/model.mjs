// Exact BigInt finite proof model, not XSH compiler/runtime.
// Independent direct bounds oracle; retained domain guard is separate.
const MAX = (1n << 63n) - 1n;
const widths = [1n, 2n, 3n, 4n, 8n];
const lengths = [...Array.from({length: 17}, (_,i)=>BigInt(i)), MAX-8n, MAX-1n, MAX];
let checked=0, admitted=0, unsafe=0, nonDivisibleSafe=0, noWidth=0, noIdentity=0, noIndex=0, noRecord=0;
let witnesses={};
function witness(kind,row){if(!witnesses[kind]) witnesses[kind]=row.map(String);}
for (const L of lengths) for(let W=1n;W<=8n;W++){
  const q=L/W;
  const indices=q<=20n?Array.from({length:Number(q)+3},(_,i)=>BigInt(i-1)):[-1n,0n,1n,q-2n,q-1n,q,q+1n];
  for(const i of indices) for(let o=-1n;o<=W+1n;o++) for(const w of widths) for(const same of [true,false]){
    const actualL=same?L:0n;
    const at=i*W+o;
    const legal=[1n,2n,4n,8n].includes(w);
    const domain=L%W===0n;
    const inIndex=i>=0n&&i<q;
    const field=o>=0n&&o+w<=W;
    const oracle=legal&&at>=0n&&at<=MAX&&at+w<=actualL&&at+w<=MAX;
    // Claimed certificate uses relation, never direct at/end check.
    const accept=same&&domain&&inIndex&&field&&legal;
    checked++;
    if(accept){admitted++;if(!oracle)unsafe++;}
    if(!domain&&same&&inIndex&&field&&legal&&oracle)nonDivisibleSafe++;
    const base=[L,W,i,o,w,actualL,at];
    if(same&&domain&&inIndex&&field&&!oracle){noWidth++;witness("noWidth",base);}
    if(!same&&domain&&inIndex&&field&&legal&&!oracle){noIdentity++;witness("noIdentity",base);}
    if(same&&domain&&field&&legal&&!inIndex&&!oracle){noIndex++;witness("noIndex",base);}
    if(same&&domain&&inIndex&&legal&&!field&&!oracle){noRecord++;witness("noRecord",base);}
  }
}
if(!admitted||unsafe||!nonDivisibleSafe||!noWidth||!noIdentity||!noIndex||!noRecord)throw Error("model controls failed");
console.log(JSON.stringify({checked,admitted,unsafe,nonDivisibleSafe,noWidth,noIdentity,noIndex,noRecord,witnesses},null,2));
