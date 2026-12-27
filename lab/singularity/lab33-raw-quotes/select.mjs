// Independent byte projection of the official Rust/Lean lexer oracle. No
// execution of source text. Source bytes are indexed through Node Buffer.
import { once } from 'node:events';
const rawPrefixes = ['rx"', 'e"', 'r"'].map(x => Buffer.from(x));
const triplePrefixes = ['rx"""', 'e"""', 'r"""'].map(x => Buffer.from(x));
const textPrefix = Buffer.from('r"');
const regexPrefix = Buffer.from('rx"');
const envPrefix = Buffer.from('e"');
const match = (b, at, p) => b.subarray(at, at+p.length).equals(p);
const raw = (b, at) => rawPrefixes.some(p => match(b,at,p));
const triple = (b, at) => triplePrefixes.some(p => match(b,at,p));
const numeric = d => d[0] === 'lex.invalid-octal' || d[0] === 'lex.invalid-float';
const supportedTag = (b,t) => t[0]===6 ? match(b,t[2],textPrefix) : t[0]===9 ? match(b,t[2],envPrefix) : t[0]===13 ? match(b,t[2],regexPrefix) : (t[0]<6 || t[0]>13) && (t[0]<29 || t[0]>31);
const supportedDiag = (b,d) => numeric(d) || (d[0]==='lex.unterminated-string' && raw(b,d[1]));
const token = (tag, keyword, start, end) => ({tag,keyword,start,end});
const diag = (code,start,end) => ({code,start,end});
function project(r,b,ordinal,group) {
  return {ordinal,origin_start:-1,name:r.name,group,source:r.source,
    eligible: !r.refused && r.tokens.every(t=>supportedTag(b,t)) && r.continuations.length===0 && r.diagnostics.every(d=>supportedDiag(b,d)),
    expected:r.tokens.map(t=>token(t[0],t[1],t[2],t[3])), diagnostics:r.diagnostics.filter(d=>supportedDiag(b,d)).map(d=>diag(...d))};
}
const commentSeen = new Set(), rawSeen = new Set();
let ordinal=-1, ordinary=0, mutation=0, comments=0, rawNl=0, rawEof=0;
async function emit(row) { if(!process.stdout.write(JSON.stringify(row)+'\n')) await once(process.stdout,'drain'); }
// The corpus is JSONL framed by literal byte LF. Unicode line/paragraph
// separators in source JSON are data and must never split a row.
async function* lines(input) {
  let pieces=[];
  for await (const chunk of input) {
    let start=0;
    while(start<chunk.length) {
      const stop=chunk.indexOf(10,start);
      if(stop<0) { pieces.push(chunk.subarray(start)); break; }
      pieces.push(chunk.subarray(start,stop));
      yield Buffer.concat(pieces).toString('utf8');
      pieces=[]; start=stop+1;
    }
  }
  if(pieces.length!==0) throw Error('corpus lacks final LF');
}
for await (const line of lines(process.stdin)) {
  let r; try {r=JSON.parse(line);} catch {throw Error(`corpus JSON framing error at ${ordinal+1}`);} ordinal++;
  const b=Buffer.from(r.source,'utf8');
  if(b.toString('utf8')!==r.source) throw Error(`non-roundtrip Unicode source at ordinal ${ordinal}`);
  if(b.length>262144) { await emit({kind:'full',selected:false,reason:'oversize'}); continue; }
  let group=null;
  if(/^(number-edge:|edge:|literal-edge:|spec-edge:|doc-edge:)/.test(r.name)) group='edge';
  else if(/^nested-(fmt|command):/.test(r.name)) group='nested';
  else if(r.name.startsWith('pair:')) group='pair';
  else if(r.name.endsWith('.xsh') && ordinary<64) {group='ordinary';ordinary++;}
  else if(r.name==='core/lib/awk.xsh') group='explicit-awk';
  else if(r.name.endsWith('.xsh~0') && mutation<64) {group='mutation';mutation++;}
  if(group!==null) await emit({kind:'full',selected:true,case:project(r,b,ordinal,group)});
  else await emit({kind:'full',selected:false,reason:'unselected'});
  if(r.refused) continue;
  if(comments<32 && Array.from(r.source).length!==b.length) {
    for(let j=0;j<r.tokens.length && comments<32;j++) {
      const t=r.tokens[j]; if(t[0]!==14) continue;
      const next=r.tokens[j+1], nl=next?.[0]===15 && next[2]===t[3] ? next:null;
      const end=nl ? nl[3]:t[3], text=b.subarray(t[2],end).toString('utf8');
      if(Array.from(text).length===end-t[2] || commentSeen.has(text)) continue;
      commentSeen.add(text); comments++;
      const expected=[token(14,-1,0,t[3]-t[2])];
      if(nl) expected.push(token(15,-1,t[3]-t[2],end-t[2]));
      expected.push(token(53,-1,end-t[2],end-t[2]));
      await emit({kind:'derived',selected:true,case:{ordinal,origin_start:t[2],name:r.name,group:'utf8-comment',source:text,eligible:true,expected,diagnostics:[]}});
    }
  }
  if(rawNl<16 || rawEof<16) for(const dg of r.diagnostics) {
    const [code,start,stop]=dg;
    if(code!=='lex.unterminated-string' || !raw(b,start) || r.tokens.some(t=>t[2]<=start && t[3]>start)) continue;
    const nl=r.tokens.find(t=>t[0]===15 && t[2]===stop);
    let group=null,end=stop;
    if(stop===b.length && rawEof<16) group='raw-eof';
    else if(nl && !triple(b,start) && rawNl<16) {group='raw-newline';end=nl[3];}
    if(group===null) continue;
    const text=b.subarray(start,end).toString('utf8'), key=group+':'+text;
    if(rawSeen.has(key)) continue;
    rawSeen.add(key); if(group==='raw-eof') rawEof++; else rawNl++;
    const expected=[];
    if(group==='raw-newline') expected.push(token(15,-1,stop-start,end-start));
    expected.push(token(53,-1,end-start,end-start));
    await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source:text,eligible:true,expected,diagnostics:[diag(code,0,stop-start)]}});
  }
}
