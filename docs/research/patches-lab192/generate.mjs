import fs from "node:fs";
import {fixtures} from "./model.mjs";
import {oracle,wire} from "./oracle.mjs";
const xshValue=x=>typeof x==="string"?JSON.stringify(x):typeof x==="number"||typeof x==="boolean"?String(x):Array.isArray(x)?"["+x.map(xshValue).join(",")+"]":"{"+Object.entries(x).map(([k,v])=>k+": "+xshValue(v)).join(", ")+"}";
fs.writeFileSync("fixtures.json",JSON.stringify(fixtures,null,2)+"\n");
fs.writeFileSync("expected.txt",fixtures.map(q=>wire(q,oracle(q))).join("\n")+"\n");
fs.writeFileSync("compare.xsh",fs.readFileSync("compare.xsh.in","utf8").replace("__FIXTURES__",xshValue(fixtures)));
