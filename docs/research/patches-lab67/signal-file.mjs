import {spawn} from "node:child_process";
import fs from "node:fs";
import path from "node:path";
const xsh=process.argv[2],file=process.argv[3];if(!xsh||!file)throw Error("usage: node signal-file.mjs XSH SCRIPT");
const root=path.resolve("signal-runs");fs.mkdirSync(root,{recursive:true});
async function run(mode,forced){
 return await new Promise((resolve,reject)=>{
  const env={...process.env,XSH_PREPARED_CACHE:"off"};delete env.XSH_INTERNAL_TEST_FORCE_FRAMES;if(forced)env.XSH_INTERNAL_TEST_FORCE_FRAMES="1";
  const cwd=fs.mkdtempSync(path.join(root,"run-")),ready=path.join(cwd,"ready");
  const c=spawn(xsh,[path.resolve(file),mode,"0"],{cwd,env,stdio:["ignore","pipe","pipe"]});
  let stdout="",stderr="",sent=false,timeout=false,witness=false;
  const check=setInterval(()=>{
   if(sent||witness)return;
   try{if(fs.readFileSync(ready,"utf8")==="ready"){witness=true;sent=c.kill("SIGTERM");}}catch(e){if(e.code!=="ENOENT")throw e}
  },10);
  const timer=setTimeout(()=>{timeout=true;c.kill("SIGKILL");},5000);
  c.stdout.on("data",b=>stdout+=b.toString());c.stderr.on("data",b=>stderr+=b.toString());
  c.once("error",e=>{clearTimeout(timer);clearInterval(check);reject(e)});
  c.once("close",(code,signal)=>{clearTimeout(timer);clearInterval(check);resolve({mode,forced,code,signal,sent,witness,timeout,stdout,stderr,marker:fs.existsSync(ready)});});
 });
}
const rows=[];
for(const forced of [false,true])for(const mode of ["interrupt-list","interrupt-all","interrupt-short"])rows.push(await run(mode,forced));
console.log(JSON.stringify(rows,null,2));
