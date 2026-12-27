const fs=require("node:fs"),path=require("node:path"),cp=require("node:child_process"),crypto=require("node:crypto");
const root="/workspace/scratch/6e35abd95a32",bin=root+"/lab120-union-capture-work/release/xsht",xsh=path.join(path.dirname(bin),"xsh");
const dirs={xts:"/tmp/lab16-full-xts.PzmMFM/source",xld:root+"/lab105-xld-source",buildlib:root+"/lab99-buildlib-source"};
const corpus="/tmp/lab17-subtraction/lab/mistakes",data=JSON.parse(fs.readFileSync("screen.out"));
const cases=new Map(JSON.parse(fs.readFileSync(path.join(corpus,"cases.json"))).map(c=>[c.name,c]));
const exact=[["xts","src/emit/printer.xsh",["emit_lines"]],["xld","src/archive/reader.xsh",["scan"]],["xld","src/io/response_files.xsh",["expand_collect"]],["buildlib","src/buildlib/xsh/check_config.xsh",["toml.decode"]],["buildlib","src/buildlib/xsh/locks.xsh",["json.decode"]]];
const api=["json.read","json.decode","csv.read"];
const hash=x=>crypto.createHash("sha256").update(x).digest("hex");
const env={...process.env,XSH_PREPARED_CACHE:"off"};
function invoke(command,args,cwd){
 const r=cp.spawnSync(command,args,{cwd,env,encoding:"utf8",timeout:15000,maxBuffer:16*1024*1024});return {status:r.status,signal:r.signal,error:r.error?.message??null,stdout:r.stdout,stderr:r.stderr};
}
function edit(src,file,allowed,hopOffsets){
 const r=invoke(bin,["highlight",file],path.dirname(file));if(r.status!==0)throw Error("highlight: "+file);
 const tokens=r.stdout.trimEnd().split("\n").filter(Boolean).map(JSON.parse);
 if(tokens.map(t=>t.text).join("")!==src)throw Error("roundtrip: "+file);
 const masked=tokens.map(t=>["string","path","regex","comment","doc-comment","interpolation"].includes(t.kind)?t.text.replace(/[^\n]/g," "):t.text).join("");
 const names=allowed.map(s=>s.replaceAll(".","\\.")).join("|"),matches=[...masked.matchAll(new RegExp("(?<![A-Za-z0-9_.])(?:"+names+")\\s*\\(","g"))],ops=[];
 for(const m of matches){
  const start=m.index,at=start+m[0].length-1;let depth=0,end=-1;
  for(let i=at;i<masked.length;i++){if(masked[i]==="(")depth++;if(masked[i]===")"&&--depth===0){end=i;break;}}
  if(end<0)continue;
  if(!hopOffsets.has(end+1)||!["?.","?["].includes(src.slice(end+1,end+3)))continue;
  ops.push({start,end:end+2,old:src.slice(start,end+2),replacement:"("+src.slice(start,end+2)+")"});
 }
 ops.sort((a,b)=>a.start-b.start);
 if(ops.some((x,i)=>i>0&&ops[i-1].end>x.start))throw Error("overlap refused "+file);
 let adapted=src;for(const op of [...ops].reverse())adapted=adapted.slice(0,op.start)+op.replacement+adapted.slice(op.end);
 return {adapted,ops};
}
function check(file,cwd){return invoke(bin,["check","--format","json",file],cwd);}
function codes(r){try{return r.stdout.trim().split("\n").filter(Boolean).map(JSON.parse).map(x=>[x.code,x.severity])}catch{return null;}}
function pair({kind,repo,rel,src,dir,file,allowed,found}){
 const expected=data.scopes[repo].sourceManifest.find(([k])=>k===rel)?.[1];
 if(hash(src)!==expected)throw Error("source hash drift "+repo+" "+rel);
 fs.writeFileSync(file,src);const {adapted,ops}=edit(src,file,allowed,new Set(found.hop.map(h=>h.offset)));
 if(!ops.length)return {kind,repo,rel,ops:0,reason:"no whitelisted direct Result call"};
 const before=check(file,dir);fs.writeFileSync(file,adapted);const after=check(file,dir);fs.writeFileSync(file,src);
 return {kind,repo,rel,ops,source:hash(src),adapted:hash(adapted),bytesBefore:Buffer.byteLength(src),bytesAfter:Buffer.byteLength(adapted),before,after,codesBefore:codes(before),codesAfter:codes(after)};
}
const rows=[];
for(const [repo,rel,allowed] of exact){
 const dir=path.resolve("repo-"+repo),file=path.join(dir,rel),src=fs.readFileSync(file,"utf8"),r=data.rows.find(r=>r.repo===repo&&r.rel===rel);
 rows.push(pair({kind:"source",repo,rel,src,dir,file,allowed,found:r.found}));
}
for(const r of data.rows.filter(r=>r.repo.startsWith("corpus-")&&r.found.hop)){
 const rel=r.rel,c=cases.get(rel.replace(/\.(accepted|submitted)\.txt$/,""));
 if(!c)throw Error("missing case "+rel);
 const dir=fs.mkdtempSync(path.resolve("historical-")),file=path.join(dir,"main.xsh"),src=fs.readFileSync(path.join(corpus,"programs",rel),"utf8");
 const module=path.join(corpus,"modules",c.task+".txt");if(fs.existsSync(module))fs.copyFileSync(module,path.join(dir,"svc.xsh"));
 try{rows.push(pair({kind:r.kind,repo:r.repo,rel,src,dir,file,allowed:api,found:r.found}));}
 finally{fs.rmSync(dir,{recursive:true,force:true});}
}
const owned=[];
for(const arm of ["a","b"]){
 const file=path.resolve("owned-"+arm+".xsh"),checked=check(file,process.cwd());
 owned.push({arm,checked,executed:checked.status===0?invoke(xsh,[file],process.cwd()):null});
}
console.log(JSON.stringify({rows,owned},null,2));
