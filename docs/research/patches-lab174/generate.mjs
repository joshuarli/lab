import {fixtures} from "./model.mjs";
import {oracle,wire} from "./oracle.mjs";
const q=JSON.stringify;
const entry=e=>"Entry(key:"+q(e.key)+",revision:"+e.revision+",size:"+e.size+",digest:"+q(e.digest)+",readyAfter:"+e.readyAfter+")";
const request=r=>"Request(key:"+q(r.key)+",revision:"+r.revision+",size:"+r.size+",digest:"+q(r.digest)+",attempt:"+r.attempt+",current:"+r.current+")";
const xsh="["+fixtures.map(f=>"Fixture(id:"+q(f.id)+",catalog:["+f.catalog.map(entry).join(",")+"],requests:["+f.requests.map(request).join(",")+"])").join(",\n")+"]";
const expected=fixtures.map(f=>{const r=oracle(f);return wire(f.id,r.result.value.reports,r.trace);}).join("\n")+"\n";
console.log(JSON.stringify({fixtures:JSON.stringify(fixtures)+"\n",xsh,expected}));
