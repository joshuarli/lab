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
const supportedTag = (b,t) => t[0]===6 ? match(b,t[2],textPrefix) || (plain(b,t[2]) && nonInterp(b,t[2],t[3]-1)) : t[0]===9 ? match(b,t[2],envPrefix) : t[0]===13 ? match(b,t[2],regexPrefix) : (t[0]<6 || t[0]>13) && (t[0]<29 || t[0]>31);
const ordinaryTriple = Buffer.from('"""');
const plain = (b,at) => b[at]===34 && !match(b,at,ordinaryTriple);
const identStart = c => c===95 || (c>=65 && c<=90) || (c>=97 && c<=122);
function nonInterp(b,start,end) {
  for(let i=start+1;i<end;i++) {
    if(b[i]===92) {i++;continue;}
    if(b[i]===36 && (b[i+1]===123 || identStart(b[i+1]))) return false;
  }
  return true;
}
const supportedDiag = (b,d) => numeric(d) || (d[0]==='lex.unterminated-string' && (raw(b,d[1]) || (plain(b,d[1]) && nonInterp(b,d[1],d[2]))));
function textValues(r) {
  return new Map(r.literals.filter(l=>l[1]?.[0]==='text' && typeof l[1][1]==='string' && l[2].length===0).map(l=>[l[0],l[1][1]]));
}

const token = (tag, keyword, start, end) => ({tag,keyword,start,end});
const diag = (code,start,end) => ({code,start,end});
function project(r,b,ordinal,group) {
  const values=textValues(r);
  return {ordinal,origin_start:-1,name:r.name,group,source:r.source,
    eligible: !r.refused && r.tokens.every(t=>supportedTag(b,t)) && r.continuations.length===0 && r.diagnostics.every(d=>supportedDiag(b,d)),
    expected:r.tokens.map(t=>token(t[0],t[1],t[2],t[3])), diagnostics:r.diagnostics.filter(d=>supportedDiag(b,d)).map(d=>diag(...d)),
    decoded_values:r.tokens.filter(t=>t[0]===6 && plain(b,t[2]) && nonInterp(b,t[2],t[3]-1)).flatMap(t=>{ const v=values.get(t[2]); return v===undefined ? [] : [{start:t[2],text:v}]; })};
}
const commentSeen = new Set(), rawSeen = new Set();
const escapedSeen = new Map();
function admitDistinct(group,text) {
  if(!escapedSeen.has(group)) escapedSeen.set(group,new Set());
  const seen=escapedSeen.get(group);
  if(seen.size>=8 || seen.has(text)) return false;
  seen.add(text);return true;
}
function escapeKinds(b,start,end) {
  const flags=new Set();
  for(let i=start+1;i<end-1;i++) {
    if(b[i]!==92) continue;
    const n=b[++i];
    if(n===36) flags.add('escaped-dollar');
    if(n===92) flags.add('escaped-backslash');
    if(n===120 && /^[0-9a-fA-F]{2}$/.test(b.subarray(i+1,i+3).toString('ascii')) && parseInt(b.subarray(i+1,i+3).toString('ascii'),16)>=128) flags.add('hex-high-byte');
    if(n===117 && b[i+1]===123) flags.add('unicode-scalar');
  }
  return flags;
}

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
      await emit({kind:'derived',selected:true,case:{ordinal,origin_start:t[2],name:r.name,group:'utf8-comment',source:text,eligible:true,expected,diagnostics:[],decoded_values:[]}});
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
    await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source:text,eligible:true,expected,diagnostics:[diag(code,0,stop-start)],decoded_values:[]}});
  }
  const values=textValues(r), invalid=r.diagnostics.filter(d=>d[0]==='lex.invalid-escape' || d[0]==='lex.invalid-string');
  if([...escapedSeen.values()].reduce((sum,v)=>sum+v.size,0)<72) {
    for(const t of r.tokens) {
      if(t[0]!==6 || !plain(b,t[2])) continue;
      const start=t[2], end=t[3], source=b.subarray(start,end).toString('utf8');
      const expected=[token(6,-1,0,end-start),token(53,-1,end-start,end-start)];
      const diagnostics=invalid.filter(d=>d[1]>=start && d[1]<end);
      const emitFragment=async(group,eligible,diags,decoded_values) => {
        if(admitDistinct(group,source)) await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source,eligible,expected,diagnostics:diags,decoded_values}});
      };
      if(!nonInterp(b,start,end-1)) {
        await emitFragment('interpolation-control',false,[],[]);
        continue;
      }
      if(diagnostics.length!==0) {
        const unknown=diagnostics.filter(d=>d[0]==='lex.invalid-escape' && b[d[1]]===92 && ![92,34,36,110,114,116,48,120,117].includes(b[d[1]+1]));
        if(unknown.length!==0) await emitFragment('unknown-escape',false,unknown.map(d=>diag(d[0],d[1]-start,d[2]-start)),[]);
        continue;
      }
      const value=values.get(start);
      if(value===undefined) continue;
      for(const group of escapeKinds(b,start,end)) await emitFragment(group,true,[],[{start:0,text:value}]);
    }
    for(const d of r.diagnostics) {
      const [code,start,stop]=d;
      if(!plain(b,start) || !nonInterp(b,start,stop)) continue;
      if(code==='lex.invalid-string') {
        const source=b.subarray(start,stop).toString('utf8'),group='invalid-utf8';
        if(admitDistinct(group,source)) await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source,eligible:false,expected:[],diagnostics:[diag(code,0,stop-start)],decoded_values:[]}});
        continue;
      }
      if(code!=='lex.unterminated-string' || r.tokens.some(t=>t[2]<=start && t[3]>start)) continue;
      const nl=r.tokens.find(t=>t[0]===15 && t[2]===stop);
      let group=null,end=stop;
      if(stop===b.length) group='ordinary-eof';
      else if(nl) {group='ordinary-newline';end=nl[3];}
      if(group===null) continue;
      const source=b.subarray(start,end).toString('utf8');
      if(!admitDistinct(group,source)) continue;
      const expected=[];
      if(group==='ordinary-newline') expected.push(token(15,-1,stop-start,end-start));
      expected.push(token(53,-1,end-start,end-start));
      await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source,eligible:true,expected,diagnostics:[diag(code,0,stop-start)],decoded_values:[]}});
    }
  }

}
