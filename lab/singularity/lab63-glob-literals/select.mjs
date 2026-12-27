// Independent byte projection of the official Rust/Lean lexer oracle. No
// execution of source text. Source bytes are indexed through Node Buffer.
import { once } from 'node:events';
import { isUtf8 } from 'node:buffer';
const rawPrefixes = ['rx"', 'e"', 'r"'].map(x => Buffer.from(x));
const triplePrefixes = ['rx"""', 'e"""', 'r"""'].map(x => Buffer.from(x));
const textPrefix = Buffer.from('r"');
const regexPrefix = Buffer.from('rx"');
const envPrefix = Buffer.from('e"');
const bytePrefix = Buffer.from('b"');
const byteTriple = Buffer.from('b"""');
const pathPrefix = Buffer.from('p"');
const pathTriple = Buffer.from('p"""');
const globPrefix = Buffer.from('g"');
const globTriple = Buffer.from('g"""');
const match = (b, at, p) => b.subarray(at, at+p.length).equals(p);
const raw = (b, at) => rawPrefixes.some(p => match(b,at,p));
const triple = (b, at) => triplePrefixes.some(p => match(b,at,p));
const numeric = d => d[0] === 'lex.invalid-octal' || d[0] === 'lex.invalid-float';
const supportedTag = (b,t,values) => t[0]===6 ? match(b,t[2],textPrefix) || (plain(b,t[2]) && nonInterp(b,t[2],t[3]-1)) || (ordinaryBlock(b,t[2]) && nonInterp(b,t[2],t[3]-3) && values.has(t[2])) : t[0]===9 ? match(b,t[2],envPrefix) : t[0]===13 ? match(b,t[2],regexPrefix) : (t[0]<6 || t[0]>13) && (t[0]<29 || t[0]>31);
const ordinaryTriple = Buffer.from('"""');
const ordinaryBlock = (b,at) => match(b,at,ordinaryTriple);
const plain = (b,at) => b[at]===34 && !ordinaryBlock(b,at);
const identStart = c => c===95 || (c>=65 && c<=90) || (c>=97 && c<=122);
function nonInterp(b,start,end) {
  for(let i=start+1;i<end;i++) {
    if(b[i]===92) {i++;continue;}
    if(b[i]===36 && (b[i+1]===123 || identStart(b[i+1]))) return false;
  }
  return true;
}
const supportedDiag = (b,d,tokens=[]) => numeric(d) || (d[0]==='lex.unterminated-string' && (raw(b,d[1]) || (plain(b,d[1]) && nonInterp(b,d[1],d[2])) || (ordinaryBlock(b,d[1]) && d[2]===b.length && nonInterp(b,d[1],d[2]) && !tokens.some(t=>t[2]<=d[1] && t[3]>d[1]))));
function textValues(r) {
  return new Map(r.literals.filter(l=>l[1]?.[0]==='text' && typeof l[1][1]==='string' && l[2].length===0).map(l=>[l[0],l[1][1]]));
}

const bytesAt=(b,at)=>match(b,at,bytePrefix);
const bytesTripleAt=(b,at)=>match(b,at,byteTriple);
function byteValues(r) {
  return new Map(r.literals.filter(l=>l[1]?.[0]==='bytes' && Array.isArray(l[1][1]) && l[1][1].every(n=>Number.isInteger(n)&&n>=0&&n<=255) && l[2].length===0).map(l=>[l[0],l[1][1]]));
}
const supportedFullTag=(b,t,values,bytevalues)=>supportedTag(b,t,values) || (t[0]===12 && bytesAt(b,t[2]) && bytevalues.has(t[2]));
const supportedFullDiag=(b,d,tokens)=>supportedDiag(b,d,tokens) || (d[0]==='lex.unterminated-bytes' && bytesAt(b,d[1]) && (d[2]===b.length || (!bytesTripleAt(b,d[1]) && (b[d[2]]===10 || b[d[2]]===13))) && !tokens.some(t=>t[2]<=d[1] && t[3]>d[1]));
const pathAt=(b,at)=>match(b,at,pathPrefix);
const pathTripleAt=(b,at)=>match(b,at,pathTriple);
const pathNonInterp=(b,start,end)=>nonInterp(b,start+1,end-(pathTripleAt(b,start)?3:1));
const supportedPathTag=(b,t,values,bytevalues)=>supportedFullTag(b,t,values,bytevalues) || (t[0]===7 && pathAt(b,t[2]) && pathNonInterp(b,t[2],t[3]) && values.has(t[2]));
const supportedPathDiag=(b,d,tokens)=>supportedFullDiag(b,d,tokens) || (d[0]==='lex.unterminated-string' && pathAt(b,d[1]) && nonInterp(b,d[1]+1,d[2]) && (d[2]===b.length || (!pathTripleAt(b,d[1]) && (b[d[2]]===10 || b[d[2]]===13))) && !tokens.some(t=>t[2]<=d[1] && t[3]>d[1]));
const globAt=(b,at)=>match(b,at,globPrefix);
const globTripleAt=(b,at)=>match(b,at,globTriple);
const globNonInterp=(b,start,end)=>nonInterp(b,start+1,end-(globTripleAt(b,start)?3:1));
const supportedGlobTag=(b,t,values,bytevalues)=>supportedPathTag(b,t,values,bytevalues) || (t[0]===8 && globAt(b,t[2]) && globNonInterp(b,t[2],t[3]) && values.has(t[2]));
const supportedGlobDiag=(b,d,tokens)=>supportedPathDiag(b,d,tokens) || (d[0]==='lex.unterminated-string' && globAt(b,d[1]) && nonInterp(b,d[1]+1,d[2]) && (d[2]===b.length || (!globTripleAt(b,d[1]) && (b[d[2]]===10 || b[d[2]]===13))) && !tokens.some(t=>t[2]<=d[1] && t[3]>d[1]));
const token = (tag, keyword, start, end) => ({tag,keyword,start,end});
const diag = (code,start,end) => ({code,start,end});
function project(r,b,ordinal,group) {
  const values=textValues(r), bytevalues=byteValues(r);
  return {ordinal,origin_start:-1,name:r.name,group,source:r.source,
    eligible: !r.refused && r.tokens.every(t=>supportedGlobTag(b,t,values,bytevalues)) && r.continuations.length===0 && r.diagnostics.every(d=>supportedGlobDiag(b,d,r.tokens)),
    expected:r.tokens.map(t=>token(t[0],t[1],t[2],t[3])), diagnostics:r.diagnostics.filter(d=>supportedGlobDiag(b,d,r.tokens)).map(d=>diag(...d)),
    decoded_values:r.tokens.filter(t=>t[0]===6 && ((plain(b,t[2]) && nonInterp(b,t[2],t[3]-1)) || (ordinaryBlock(b,t[2]) && nonInterp(b,t[2],t[3]-3)))).flatMap(t=>{ const v=values.get(t[2]); return v===undefined ? [] : [{start:t[2],text:v}]; }),
    parser_diagnostics:r.literals.filter(l=>ordinaryBlock(b,l[0])||bytesAt(b,l[0])||pathAt(b,l[0])||globAt(b,l[0])).flatMap(l=>l[2].map(d=>diag(...d))),
    decoded_bytes_values:r.tokens.filter(t=>t[0]===12 && bytesAt(b,t[2]) && bytevalues.has(t[2])).map(t=>({start:t[2],data:bytevalues.get(t[2])})),
    decoded_path_values:r.tokens.filter(t=>t[0]===7 && pathAt(b,t[2]) && pathNonInterp(b,t[2],t[3]) && values.has(t[2])).map(t=>({start:t[2],text:values.get(t[2])})),
    decoded_glob_values:r.tokens.filter(t=>t[0]===8 && globAt(b,t[2]) && globNonInterp(b,t[2],t[3]) && values.has(t[2])).map(t=>({start:t[2],text:values.get(t[2])}))};
}
const commentSeen = new Set(), rawSeen = new Set();
const escapedSeen = new Map();
const blockSeen = new Map();
const byteSeen = new Map();
const pathSeen = new Map();
const globSeen = new Map();
function admitGlob(group,text) {
  if(!globSeen.has(group)) globSeen.set(group,new Set());
  const seen=globSeen.get(group);
  if(seen.size>=8 || seen.has(text)) return false;
  seen.add(text);return true;
}
function admitPath(group,text) {
  if(!pathSeen.has(group)) pathSeen.set(group,new Set());
  const seen=pathSeen.get(group);
  if(seen.size>=8 || seen.has(text)) return false;
  seen.add(text);return true;
}
function admitBytes(group,text) {
  if(!byteSeen.has(group)) byteSeen.set(group,new Set());
  const seen=byteSeen.get(group);
  if(seen.size>=8 || seen.has(text)) return false;
  seen.add(text);return true;
}
function admitBlock(group,text) {
  if(!blockSeen.has(group)) blockSeen.set(group,new Set());
  const seen=blockSeen.get(group);
  if(seen.size>=8 || seen.has(text)) return false;
  seen.add(text);return true;
}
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
async function emit(row) { if(row.case && !row.case.parser_diagnostics) row.case.parser_diagnostics=[]; if(row.case && !row.case.decoded_bytes_values) row.case.decoded_bytes_values=[]; if(row.case && !row.case.decoded_path_values) row.case.decoded_path_values=[]; if(row.case && !row.case.decoded_glob_values) row.case.decoded_glob_values=[]; if(!process.stdout.write(JSON.stringify(row)+'\n')) await once(process.stdout,'drain'); }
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

  const horizontal=bytes=>bytes.every(n=>n===32 || n===9);
  const physicalEnd=(at,limit=b.length)=>{while(at<limit && b[at]!==10 && b[at]!==13)at++;return at;};
  const lineBreak=(at)=>(b[at]===13 && b[at+1]===10)?2:(b[at]===13||b[at]===10)?1:0;
  for(const t of r.tokens) {
    if(t[0]!==6 || !ordinaryBlock(b,t[2])) continue;
    const start=t[2], tokenEnd=t[3], contentStart=start+3, close=tokenEnd-3;
    const sourceToken=b.subarray(start,tokenEnd).toString('utf8');
    const literal=r.literals.find(l=>l[0]===start);
    const lexicalInvalid=invalid.filter(d=>d[1]>=start && d[1]<tokenEnd);
    const noInterp=nonInterp(b,start,close);
    const expectedToken=[token(6,-1,0,tokenEnd-start),token(53,-1,tokenEnd-start,tokenEnd-start)];
    const parserDiags=(literal?.[2]||[]).map(d=>diag(d[0],d[1]-start,d[2]-start));
    async function simpleRefusal(group,lexicalDiags,parser_diagnostics=[]) {
      if(admitBlock(group,sourceToken))await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source:sourceToken,eligible:false,expected:expectedToken,diagnostics:lexicalDiags,decoded_values:[],parser_diagnostics}});
    }
    if(!noInterp) { await simpleRefusal('triple-interpolation',[]); continue; }
    if(lexicalInvalid.some(d=>d[0]==='lex.invalid-escape')) {
      await simpleRefusal('triple-invalid-escape',lexicalInvalid.map(d=>diag(d[0],d[1]-start,d[2]-start))); continue;
    }
    const open=lineBreak(contentStart);
    let closingLine=close;
    while(closingLine>contentStart && b[closingLine-1]!==13 && b[closingLine-1]!==10) closingLine--;
    const margin=b.subarray(closingLine,close);
    const suffixEnd=physicalEnd(tokenEnd);
    const suffix=b.subarray(tokenEnd,suffixEnd);
    const suffixOk=horizontal(suffix), marginOk=horizontal(margin), structural=!!open && marginOk && suffixOk;
    if(structural && parserDiags.some(d=>d.code==='parse.block-string-margin') && !lexicalInvalid.length) {
      await simpleRefusal('block-invalid-margin',[],parserDiags); continue;
    }
    if(!values.has(start) || lexicalInvalid.length) continue;
    const end=suffixOk?tokenEnd:suffixEnd;
    const fragment=b.subarray(start,end).toString('utf8');
    const spanTokens=r.tokens.filter(t=>t[0]!==53 && t[2]>=start && t[2]<end);
    if(spanTokens.some(x=>x[3]>end || !supportedTag(b,x,values)) || r.tokens.some(x=>x[2]<start && x[3]>start))continue;
    const spanDiags=r.diagnostics.filter(d=>d[1]>=start && d[1]<end);
    if(spanDiags.some(d=>d[2]>end || !supportedDiag(b,d,r.tokens)))continue;
    if(r.continuations?.some(c=>c[0]>=start && c[0]<end))continue;
    const expected=spanTokens.map(x=>token(x[0],x[1],x[2]-start,x[3]-start)); expected.push(token(53,-1,end-start,end-start));
    const decoded_values=spanTokens.filter(x=>x[0]===6 && ((plain(b,x[2])&&nonInterp(b,x[2],x[3]-1)) || (ordinaryBlock(b,x[2])&&nonInterp(b,x[2],x[3]-3)))).flatMap(x=>values.has(x[2])?[{start:x[2]-start,text:values.get(x[2])}]:[]);
    const diagnostics=spanDiags.map(d=>diag(d[0],d[1]-start,d[2]-start));
    const groups=[];
    if(structural) {
      if(margin.length && values.get(start).length)groups.push('block-nonempty-margin');
      if(!margin.length)groups.push('block-zero-margin');
      if(margin.includes(9))groups.push('block-tab-margin');
      if(b.subarray(contentStart,close).includes(13))groups.push('block-crlf');
      const bodyStart=contentStart+open;
      const closingBreak=(closingLine>1&&b[closingLine-2]===13&&b[closingLine-1]===10)?closingLine-2:closingLine-1;
      const bodyEnd=Math.max(bodyStart,closingBreak);
      for(let at=bodyStart;at<bodyEnd;) {
        const stop=physicalEnd(at,bodyEnd), line=b.subarray(at,stop),text=line.toString('utf8');
        // Rust White_Space property, ECMAScript Unicode property (not trim).
        if(/^\p{White_Space}*$/u.test(text)) {
          if(!groups.includes('block-blank-line'))groups.push('block-blank-line');
          if([...text].some(c=>c.codePointAt(0)>127) && !groups.includes('block-unicode-blank'))groups.push('block-unicode-blank');
          let matched=0;while(matched<margin.length&&matched<line.length&&margin[matched]===line[matched])matched++;
          if(matched<margin.length && !groups.includes('block-partial-blank-margin'))groups.push('block-partial-blank-margin');
        }
        at=stop+lineBreak(stop);
      }
    } else {
      if(!open || !marginOk)groups.push('triple-inline');
      if(open&&marginOk&&!suffixOk)groups.push('triple-suffix');
    }
    if(b.subarray(contentStart,close).includes(92))groups.push('triple-escaped');
    for(const group of groups)if(admitBlock(group,fragment))await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source:fragment,eligible:true,expected,diagnostics,decoded_values,parser_diagnostics:[]}});
  }
  for(const d of r.diagnostics) {
    const [code,start,stop]=d;
    if(!ordinaryBlock(b,start)||!nonInterp(b,start,stop))continue;
    const fragment=b.subarray(start,stop).toString('utf8');
    if(code==='lex.invalid-string') {
      const group='triple-invalid-utf8';
      if(admitBlock(group,fragment))await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source:fragment,eligible:false,expected:[],diagnostics:[diag(code,0,stop-start)],decoded_values:[],parser_diagnostics:[]}});
    } else if(code==='lex.unterminated-string' && stop===b.length && !r.tokens.some(t=>t[2]<=start&&t[3]>start)) {
      const group='triple-eof';
      if(admitBlock(group,fragment))await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source:fragment,eligible:true,expected:[token(53,-1,stop-start,stop-start)],diagnostics:[diag(code,0,stop-start)],decoded_values:[],parser_diagnostics:[]}});
    }
  }

  const bytevalues=byteValues(r);
  const byteInvalid=r.diagnostics.filter(d=>d[0]==='lex.invalid-escape'||d[0]==='lex.invalid-bytes-escape');
  for(const t of r.tokens) {
    if(t[0]!==12 || !bytesAt(b,t[2]))continue;
    const start=t[2],end=t[3],triple=bytesTripleAt(b,start),delimiter=triple?3:1;
    const contentStart=start+1+delimiter,close=end-delimiter;
    const source=b.subarray(start,end).toString('utf8');
    const expected=[token(12,-1,0,end-start),token(53,-1,end-start,end-start)];
    const literal=r.literals.find(l=>l[0]===start);
    const parser_diagnostics=(literal?.[2]||[]).map(d=>diag(d[0],d[1]-start,d[2]-start));
    const invalids=byteInvalid.filter(d=>d[1]>=start && d[1]<end);
    if(invalids.length) {
      let groups=new Set();
      for(const d of invalids) {
        if(d[0]==='lex.invalid-bytes-escape' && b[d[1]]===92 && b[d[1]+1]===117) groups.add('bytes-invalid-unicode');
        else if(d[0]==='lex.invalid-escape' && b[d[1]]===92 && b[d[1]+1]===36) groups.add('bytes-invalid-dollar');
        else if(d[0]==='lex.invalid-escape')groups.add('bytes-invalid-other');
      }
      for(const group of groups)if(admitBytes(group,source))await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source,eligible:false,expected,diagnostics:invalids.map(d=>diag(d[0],d[1]-start,d[2]-start)),decoded_values:[],decoded_bytes_values:[],parser_diagnostics}});
      continue;
    }
    if(!bytevalues.has(start) || r.diagnostics.some(d=>d[1]>=start && d[1]<end))continue;
    const data=bytevalues.get(start);
    const groups=new Set();
    if(!isUtf8(Buffer.from(data)))groups.add('bytes-nonutf8');
    if(data.includes(0))groups.add('bytes-nul');
    if(data.some(n=>n>=128))groups.add('bytes-high');
    if(data.includes(255))groups.add('bytes-ff');
    if(b.subarray(contentStart,close).some(n=>n>=128))groups.add('bytes-source-unicode');
    for(let i=contentStart;i<close;i++) {
      if(b[i]===92) {
        const n=b[++i];
        if(n===120)groups.add('bytes-hex');
        if([92,34,110,114,116,48].includes(n))groups.add('bytes-simple');
      } else if(b[i]===36&&(b[i+1]===123||identStart(b[i+1]))) groups.add('bytes-dollar');
    }
    if(triple) {
      groups.add('bytes-triple');
      let closingLine=close;
      while(closingLine>contentStart && b[closingLine-1]!==13 && b[closingLine-1]!==10)closingLine--;
      if(lineBreak(contentStart)&&horizontal(b.subarray(closingLine,close)))groups.add('bytes-triple-layout');
    }
    for(const group of groups)if(admitBytes(group,source))await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source,eligible:true,expected,diagnostics:[],decoded_values:[],decoded_bytes_values:[{start:0,data}],parser_diagnostics:[]}});
  }
  for(const dg of r.diagnostics) {
    const [code,start,stop]=dg;
    if(code!=='lex.unterminated-bytes'||!bytesAt(b,start)||r.tokens.some(t=>t[2]<=start&&t[3]>start))continue;
    const triple=bytesTripleAt(b,start);
    const nl=r.tokens.find(t=>t[0]===15 && t[2]===stop);
    let group=null,end=stop;
    if(stop===b.length)group=triple?'bytes-triple-eof':'bytes-eof';
    else if(nl&&!triple){group='bytes-newline';end=nl[3];}
    if(group===null)continue;
    const source=b.subarray(start,end).toString('utf8');
    if(!admitBytes(group,source))continue;
    const expected=[];
    if(group==='bytes-newline')expected.push(token(15,-1,stop-start,end-start));
    expected.push(token(53,-1,end-start,end-start));
    await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source,eligible:true,expected,diagnostics:[diag(code,0,stop-start)],decoded_values:[],decoded_bytes_values:[],parser_diagnostics:[]}});
  }

  for(const t of r.tokens) {
    if(t[0]!==7 || !pathAt(b,t[2]))continue;
    const start=t[2],end=t[3],triple=pathTripleAt(b,start),delimiter=triple?3:1;
    const contentStart=start+1+delimiter,close=end-delimiter;
    const source=b.subarray(start,end).toString('utf8');
    const expected=[token(7,-1,0,end-start),token(53,-1,end-start,end-start)];
    const literal=r.literals.find(l=>l[0]===start);
    const parser_diagnostics=(literal?.[2]||[]).map(d=>diag(d[0],d[1]-start,d[2]-start));
    const lexical=r.diagnostics.filter(d=>d[1]>=start&&d[1]<end);
    const noInterp=pathNonInterp(b,start,end);
    async function refuseFragment(group,diagnostics=[]) {
      if(admitPath(group,source))await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source,eligible:false,expected,diagnostics,decoded_values:[],decoded_bytes_values:[],decoded_path_values:[],parser_diagnostics}});
    }
    if(lexical.some(d=>d[0]==='lex.invalid-escape'))await refuseFragment('path-invalid-escape',lexical.map(d=>diag(d[0],d[1]-start,d[2]-start)));
    if(!noInterp) {
      if(parser_diagnostics.some(d=>d.code==='parse.path-string-interpolation'))await refuseFragment('path-interpolation-parser',lexical.map(d=>diag(d[0],d[1]-start,d[2]-start)));
      else if(values.has(start) && !lexical.length)await refuseFragment('path-interpolation-mask');
      continue;
    }
    if(lexical.length || !values.has(start))continue;
    const value=values.get(start),groups=new Set();
    if(value.startsWith('/'))groups.add('path-absolute');
    else if(value.length)groups.add('path-relative');
    if(value.split('/').includes('..'))groups.add('path-dotdot');
    if(value.split('/').includes('.'))groups.add('path-dot');
    if(value.includes('//'))groups.add('path-repeated-separator');
    if(value.endsWith('/'))groups.add('path-trailing-slash');
    if(value.includes(' '))groups.add('path-space');
    if([...value].some(ch=>ch.codePointAt(0)>127))groups.add('path-unicode');
    for(let i=contentStart;i<close;i++) {
      if(b[i]===92) {
        const n=b[++i];
        if(n===36)groups.add('path-escaped-dollar');
        if(n===92)groups.add('path-escaped-backslash');
        if(n===120 && /^[0-9a-fA-F]{2}$/.test(b.subarray(i+1,i+3).toString('ascii')) && parseInt(b.subarray(i+1,i+3).toString('ascii'),16)>=128)groups.add('path-hex-high');
      } else if(b[i]===36 && b[i+1]!==123 && !identStart(b[i+1]))groups.add('path-literal-dollar');
    }
    if(triple) {
      groups.add('path-triple');
      let closingLine=close;
      while(closingLine>contentStart && b[closingLine-1]!==13 && b[closingLine-1]!==10)closingLine--;
      if(lineBreak(contentStart)&&horizontal(b.subarray(closingLine,close)))groups.add('path-triple-layout');
    }
    for(const group of groups)if(admitPath(group,source))await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source,eligible:true,expected,diagnostics:[],decoded_values:[],decoded_bytes_values:[],decoded_path_values:[{start:0,text:value}],parser_diagnostics:[]}});
  }
  for(const dg of r.diagnostics) {
    const [code,start,stop]=dg;
    if(!pathAt(b,start))continue;
    if(code==='lex.invalid-string') {
      const group='path-invalid-utf8',source=b.subarray(start,stop).toString('utf8');
      if(admitPath(group,source))await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source,eligible:false,expected:[],diagnostics:[diag(code,0,stop-start)],decoded_values:[],decoded_bytes_values:[],decoded_path_values:[],parser_diagnostics:[]}});
      continue;
    }
    if(code!=='lex.unterminated-string'||!nonInterp(b,start+1,stop)||r.tokens.some(t=>t[2]<=start&&t[3]>start))continue;
    const triple=pathTripleAt(b,start),nl=r.tokens.find(t=>t[0]===15&&t[2]===stop);
    let group=null,end=stop;
    if(stop===b.length)group=triple?'path-triple-eof':'path-eof';
    else if(nl&&!triple){group='path-newline';end=nl[3];}
    if(group===null)continue;
    const source=b.subarray(start,end).toString('utf8');
    if(!admitPath(group,source))continue;
    const expected=[];
    if(group==='path-newline')expected.push(token(15,-1,stop-start,end-start));
    expected.push(token(53,-1,end-start,end-start));
    await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source,eligible:true,expected,diagnostics:[diag(code,0,stop-start)],decoded_values:[],decoded_bytes_values:[],decoded_path_values:[],parser_diagnostics:[]}});
  }

  for(const t of r.tokens) {
    if(t[0]!==8 || !globAt(b,t[2]))continue;
    const start=t[2],end=t[3],triple=globTripleAt(b,start),delimiter=triple?3:1;
    const contentStart=start+1+delimiter,close=end-delimiter;
    const source=b.subarray(start,end).toString('utf8');
    const expected=[token(8,-1,0,end-start),token(53,-1,end-start,end-start)];
    const literal=r.literals.find(l=>l[0]===start);
    const parser_diagnostics=(literal?.[2]||[]).map(d=>diag(d[0],d[1]-start,d[2]-start));
    const lexical=r.diagnostics.filter(d=>d[1]>=start&&d[1]<end);
    const invalidStar=lexical.filter(d=>d[0]==='lex.invalid-escape'&&b[d[1]]===92&&b[d[1]+1]===42);
    const invalidOther=lexical.filter(d=>d[0]==='lex.invalid-escape'&&!(b[d[1]]===92&&b[d[1]+1]===42));
    const noInterp=globNonInterp(b,start,end);
    async function refuseFragment(group,diagnostics=[]) {
      if(admitGlob(group,source))await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source,eligible:false,expected,diagnostics,decoded_values:[],decoded_bytes_values:[],decoded_path_values:[],decoded_glob_values:[],parser_diagnostics}});
    }
    if(invalidStar.length)await refuseFragment('glob-invalid-star',lexical.map(d=>diag(d[0],d[1]-start,d[2]-start)));
    if(invalidOther.length)await refuseFragment('glob-invalid-escape',lexical.map(d=>diag(d[0],d[1]-start,d[2]-start)));
    if(!noInterp) {if(values.has(start)&&!lexical.length)await refuseFragment('glob-interpolation-mask');continue;}
    if(lexical.length||!values.has(start))continue;
    const value=values.get(start),groups=new Set();
    if(value.includes('*'))groups.add('glob-star');
    if(value.includes('**'))groups.add('glob-globstar');
    if(value.includes('?'))groups.add('glob-question');
    if(value.includes('[')&&value.includes(']'))groups.add('glob-bracket');
    if(value.includes('{')&&value.includes('}'))groups.add('glob-brace');
    if(value.includes('/'))groups.add('glob-slash');
    if(value.startsWith('.'))groups.add('glob-leading-dot');
    if([...value].some(ch=>ch.codePointAt(0)>127))groups.add('glob-unicode');
    if(value.includes(String.fromCharCode(92)+'*'))groups.add('glob-backslash-star');
    for(let i=contentStart;i<close;i++) {
      if(b[i]===92) {
        const n=b[++i];
        if(n===36)groups.add('glob-escaped-dollar');
        if(n===92)groups.add('glob-escaped-backslash');
        if(n===120 && /^[0-9a-fA-F]{2}$/.test(b.subarray(i+1,i+3).toString('ascii')) && parseInt(b.subarray(i+1,i+3).toString('ascii'),16)>=128)groups.add('glob-hex-high');
      } else if(b[i]===36 && b[i+1]!==123 && !identStart(b[i+1]))groups.add('glob-literal-dollar');
    }
    if(triple) {
      groups.add('glob-triple');
      let closingLine=close;
      while(closingLine>contentStart && b[closingLine-1]!==13 && b[closingLine-1]!==10)closingLine--;
      if(lineBreak(contentStart)&&horizontal(b.subarray(closingLine,close)))groups.add('glob-triple-layout');
    }
    for(const group of groups)if(admitGlob(group,source))await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source,eligible:true,expected,diagnostics:[],decoded_values:[],decoded_bytes_values:[],decoded_path_values:[],decoded_glob_values:[{start:0,text:value}],parser_diagnostics:[]}});
  }
  for(const dg of r.diagnostics) {
    const [code,start,stop]=dg;
    if(!globAt(b,start))continue;
    if(code==='lex.invalid-string') {
      const group='glob-invalid-utf8',source=b.subarray(start,stop).toString('utf8');
      if(admitGlob(group,source))await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source,eligible:false,expected:[],diagnostics:[diag(code,0,stop-start)],decoded_values:[],decoded_bytes_values:[],decoded_path_values:[],decoded_glob_values:[],parser_diagnostics:[]}});
      continue;
    }
    if(code!=='lex.unterminated-string'||!nonInterp(b,start+1,stop)||r.tokens.some(t=>t[2]<=start&&t[3]>start))continue;
    const triple=globTripleAt(b,start),nl=r.tokens.find(t=>t[0]===15&&t[2]===stop);
    let group=null,end=stop;
    if(stop===b.length)group=triple?'glob-triple-eof':'glob-eof';
    else if(nl&&!triple){group='glob-newline';end=nl[3];}
    if(group===null)continue;
    const source=b.subarray(start,end).toString('utf8');
    if(!admitGlob(group,source))continue;
    const expected=[];
    if(group==='glob-newline')expected.push(token(15,-1,stop-start,end-start));
    expected.push(token(53,-1,end-start,end-start));
    await emit({kind:'derived',selected:true,case:{ordinal,origin_start:start,name:r.name,group,source,eligible:true,expected,diagnostics:[diag(code,0,stop-start)],decoded_values:[],decoded_bytes_values:[],decoded_path_values:[],decoded_glob_values:[],parser_diagnostics:[]}});
  }

}
