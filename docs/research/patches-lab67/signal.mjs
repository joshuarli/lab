import {spawn} from "node:child_process";
const xsh=process.argv[2],file=process.argv[3];if(!xsh||!file)throw Error("usage: node signal.mjs XSH SCRIPT");
async function run(mode,forced){
 return await new Promise((resolve,reject)=>{
  const env={...process.env,XSH_PREPARED_CACHE:"off"};delete env.XSH_INTERNAL_TEST_FORCE_FRAMES;if(forced)env.XSH_INTERNAL_TEST_FORCE_FRAMES="1";
  const c=spawn(xsh,[file,mode,"0"],{env,stdio:["ignore","pipe","pipe"]});
  let stdout="",stderr="",sent=false,timeout=false;
  const timer=setTimeout(()=>{timeout=true;c.kill("SIGKILL");},5000);
  c.stdout.on("data",b=>{stdout+=b.toString();if(!sent&&stdout.split("\n").includes("ready")){sent=c.kill("SIGTERM");}});
  c.stderr.on("data",b=>stderr+=b.toString());
  c.once("error",e=>{clearTimeout(timer);reject(e)});
  c.once("close",(code,signal)=>{clearTimeout(timer);resolve({mode,forced,code,signal,sent,timeout,stdout,stderr});});
 });
}
const rows=[];
for(const forced of [false,true])for(const mode of ["interrupt-list","interrupt-all","interrupt-short"])rows.push(await run(mode,forced));
console.log(JSON.stringify(rows,null,2));
