const fs=require("node:fs"),path=require("node:path"),cp=require("node:child_process"),crypto=require("node:crypto");
const root="/workspace/scratch/6e35abd95a32", bin=root+"/lab120-union-capture-work/release/xsht";
const repos={xts:"/tmp/lab16-full-xts.PzmMFM/source",xld:root+"/lab105-xld-source",buildlib:root+"/lab99-buildlib-source"};
const scopes={}, rows=[],issues=[];
const hash=s=>crypto.createHash("sha256").update(s).digest("hex");
const patterns={hop:/\?\.(?!\.)|\?\[/g,negReadScreen:/(?<!\?)\[\s*-\s*\d+\s*\]/g,comprehension:/\[[^\]\n]{0,240}\bfor\b[^\]\n]{0,240}\]/g,collect:/\bcollect\s*\{/g};
function scan(repo,rel,f,kind){
 const src=fs.readFileSync(f,"utf8"),stat=scopes[repo]??={files:0,prefilter:0,highlighted:0,issues:0,sourceManifest:[]};stat.files++;stat.sourceManifest.push([rel,hash(src)]);
 if(!/\?\.|\?\[|\[\s*-\s*\d+\s*\]|\bfor\b|\bcollect\s*\{/.test(src))return;stat.prefilter++;
 const r=cp.spawnSync(bin,["highlight",f],{encoding:"utf8",timeout:10000,maxBuffer:32*1024*1024});
 if(r.status!==0){stat.issues++;issues.push({repo,rel,kind,status:r.status,stderr:r.stderr?.slice(0,500)});return;}
 let tokens;try{tokens=r.stdout.trimEnd().split("\n").filter(Boolean).map(JSON.parse)}catch(e){stat.issues++;issues.push({repo,rel,kind,reason:"json"});return;}
 if(tokens.map(t=>t.text).join("")!==src){stat.issues++;issues.push({repo,rel,kind,reason:"roundtrip"});return;}
 stat.highlighted++;
 // This is token-highlight masking, not typed AST. Interpolation is deliberately
 // excluded with other opaque ranges; nested bracket and multiline comprehension
 // screens are incomplete. Never classify the receiver by punctuation alone.
 const masked=tokens.map(t=>["string","path","regex","comment","doc-comment","interpolation"].includes(t.kind)?t.text.replace(/[^\n]/g," "):t.text).join("");
 const found={};
 for(const [k,re] of Object.entries(patterns)){
  found[k]=[...masked.matchAll(re)].map(m=>{
   const i=m.index,line=src.slice(0,i).split("\n").length,lo=src.lastIndexOf("\n",i)+1,hi=src.indexOf("\n",i),full=src.slice(lo,hi<0?src.length:hi).trim();
   return {line,offset:i,token:m[0],source:full};
  });
  if(!found[k].length)delete found[k];
 }
 if(Object.keys(found).length)rows.push({repo,rel,kind,found});
}
for(const [repo,dir] of Object.entries(repos)){
 const r=cp.spawnSync("git",["-C",dir,"ls-files","-z","--","*.xsh"],{encoding:"utf8",maxBuffer:4*1024*1024});if(r.status!==0)throw Error("git paths "+repo);
 for(const rel of r.stdout.split("\0").filter(Boolean))scan(repo,rel,path.join(dir,rel),/(^|\/)(tests?|fixtures?|dev|benchmarks?|bench|ci|evaluation|conformance)(\/|$)|[-_]test\.xsh$/.test(rel)?"test-dev":"other");
}
const corpus="/tmp/lab17-subtraction/lab/mistakes",cases=JSON.parse(fs.readFileSync(corpus+"/cases.json","utf8"));
for(const c of cases)for(const k of ["accepted","submitted"]){
 const rel=c.name+"."+k+".txt";scan("corpus-"+k,rel,corpus+"/programs/"+rel,k);
}
const totals={};for(const r of rows){const counts=totals[r.repo+" "+r.kind]??={};for(const [k,v] of Object.entries(r.found))counts[k]=(counts[k]??0)+v.length;}
console.log(JSON.stringify({scopes,issues,totals,rows},null,2));
