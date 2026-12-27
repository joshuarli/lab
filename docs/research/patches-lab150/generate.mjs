// Pure output generation; run by the authoring harness, never by candidate language.
import {fixtures} from "./fixture-gen.mjs";
import {oracle,wire} from "./oracle.mjs";
import {programs,report} from "./planner.mjs";
const q=JSON.stringify;
const xsh=fixtures.map(f=>"Fixture(id:"+q(f.id)+",policy:"+f.policy+",jobs:["+f.jobs.map(j=>"Job(key:"+q(j.key)+",needs:"+q(j.needs)+",current:"+j.current+",target:"+j.target+",hold:"+j.hold+")").join(",")+"])").join(",\n");
const result={fixtures:JSON.stringify(fixtures)+"\n",xsh:"[\n"+xsh+"\n]",ts:JSON.stringify(fixtures),oracle:fixtures.map(f=>wire(f.id,oracle(f))).join("\n")+"\n",sizes:Object.fromEntries(Object.entries({...programs,adapter:report}).map(([k,v])=>[k,{bytes:v.length,words:v.trim().split(/\s+/).length}]))};
console.log(JSON.stringify(result));
