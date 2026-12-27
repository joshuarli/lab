// Actual LAB150 S graph algorithm unchanged. Only explicitly audited report seam differs.
import {programs,report,input} from './graph/planner.mjs';
export const graphBase=programs.S;
export const historical=report;
const emit=`fn transferReport(label:Text,payload:[Text],classification:Text){#{kind:"transfer",label:label,payload:payload,classification:classification,decisions:empty<Decision>}}\n`;
// Ordinary helper is equally available to the incumbent (stronger than old duplicated bodies).
const factored=report.replace(/(Graph\.[A-Za-z]+|Job\.Stop)\((\w+)\)=>\{#\{kind:"transfer",label:"([\w.]+)",payload:(\[\w+\]|\w+),classification:"(\w+)",decisions:empty<Decision>\}\}/g,(_m,label,p,identity,payload,kind)=>`${label}(${p})=>{transferReport("${identity}",${payload},"${kind}")}`);
export const factoredReport=emit+factored;
const five=["Graph.Duplicate","Graph.Negative","Graph.Self","Graph.Missing","Graph.DuplicateDep"];
const old=five.map(label=>`  ${label}(k)=>{transferReport("${label}",[k],"fail")};`).join('\n');
if(!factored.includes(old))throw Error('graph adapter seam changed');
export const groupedReport=emit+factored.replace(old,`  ${five.join(',')}(label,k)=>{transferReport(label,[k],"fail")};`);
export {input};
// New finite independent generic callback domain: four choices (0 success, A/B/C),
// and two possible handler transfers R/S. The body is shared exactly once.
export const declarations=`outcome E.A Text; outcome E.B Text; outcome E.C Int; outcome E.R Text; outcome E.S Int;\n`;
const fnPrefix=`fn dispatch(f,g,n:Int){`;
const body='handle {f(n)} with {';
const suffix='}}\nfn collected(f,g,n:Int){capture(fun(){dispatch(f,g,n)})}\nfn forwarded(f,g,n:Int){resume(collected(f,g,n))}\n';
export const singleGeneric=declarations+fnPrefix+body+'E.A(p)=>{let visit=note("route:E.A");g("E.A",p)}; E.B(p)=>{let visit=note("route:E.B");g("E.B",p)};'+suffix;
export const groupGeneric=declarations+fnPrefix+body+'E.A,E.B(label,p)=>{let visit=note("route:"+label);g(label,p)};'+suffix;
const fDefault='"ordinary"';
export function callbacks(fmask,gmask){
 let f=fDefault;
 if(fmask&4)f=`if n==3 {raise E.C(73)} else {${f}}`;
 if(fmask&2)f=`if n==2 {raise E.B("beta")} else {${f}}`;
 if(fmask&1)f=`if n==1 {raise E.A("alpha")} else {${f}}`;
 let g='label+":"+p';
 if(gmask&2)g=`if label=="E.B" {raise E.S(89)} else {${g}}`;
 if(gmask&1)g=`if label=="E.A" {raise E.R(label+":"+p)} else {${g}}`;
 return `fn f(n:Int)->Text{let visited=note("f");${f}}\nfn g(label:Text,p:Text)->Text{let visited=note("g:"+label);${g}}\n`;
}
export function genericCases(){const out=[];for(let f=0;f<8;f++)for(let g=0;g<4;g++)for(let n=0;n<4;n++)for(const mode of ['dispatch','collected','forwarded'])out.push({f,g,n,mode});return out;}
// Group type compatibility extends to structurally identical concrete record payloads,
// but never merges heterogeneous records or differing latent captured row types.
export const recordControl=`outcome Rec.A {k:Text,n:Int}; outcome Rec.B {n:Int,k:Text};
fn one(b:Bool)->Text{if b {raise Rec.A(#{k:"a",n:2})} else {raise Rec.B(#{n:7,k:"b"})}}
fn main(){[handle {one(true)} with {Rec.A,Rec.B(id,p)=>{id+":"+p.k};},handle {one(false)} with {Rec.A,Rec.B(id,p)=>{id+":"+p.k};}]}`;
export const refusals=[
 ['heterogeneous',declarations+'fn go(b:Bool)->Text{if b {raise E.A("a")} else {raise E.C(2)}} fn main(){handle {go(true)} with {E.A,E.C(label,p)=>{"recovered"};}}','T_GROUP_PAYLOAD'],
 ['overlap',declarations+'fn go(b:Bool)->Text{if b {raise E.A("a")} else {raise E.B("b")}} fn main(){handle {go(true)} with {E.A,E.B(label,p)=>{p}; E.A(p)=>{p};}}','T_DUP_ARM'],
 ['repeated-member',declarations+'fn main(){handle {raise E.A("a")} with {E.A,E.A(label,p)=>{p};}}','T_DUP_ARM'],
 ['unknown-member',declarations+'fn main(){handle {raise E.A("a")} with {E.A,E.Z(label,p)=>{p};}}','T_UNKNOWN_LABEL'],
 ['absent-member',declarations+'fn main(){handle {raise E.A("a")} with {E.A,E.B(label,p)=>{p};}}','T_UNUSED_ARM'],
 ['duplicate-binders',declarations+'fn go(b:Bool)->Text{if b {raise E.A("a")} else {raise E.B("b")}} fn main(){handle {go(true)} with {E.A,E.B(p,p)=>{p};}}','T_BINDING'],
 ['dynamic-label-refused',declarations+'fn go(b:Bool)->Text{if b {raise E.A("a")} else {raise E.B("b")}} fn main(){handle {go(true)} with {E.A,E.B(label,p)=>{raise label(p)};}}','P_LABEL'],
 ['missing-witness',declarations+'fn main(){handle {raise E.A("a")} with {E.A,E.B(p)=>{p};}}','P_EXPECT'],
 ['single-two-binders',declarations+'fn main(){handle {raise E.A("a")} with {E.A(id,p)=>{p};}}','P_EXPECT'],
 ['wrong-payload',declarations+'fn go(b:Bool)->Text{if b {raise E.A("a")} else {raise E.B("b")}} fn use(x:Int){x} fn main(){handle {go(true)} with {E.A,E.B(label,p)=>{use(p)};}}','I_TYPE'],
 ['captured-row-mismatch',declarations+'outcome Wrap.A Captured[Int,!{E.R}]; outcome Wrap.B Captured[Int,!{E.S}]; fn go(b:Bool)->Unit{if b {raise Wrap.A(capture(fun(){if b {raise E.R("r")} else {1}}))} else {raise Wrap.B(capture(fun(){if b {raise E.S(2)} else {1}}))}} fn main(){handle {go(true)} with {Wrap.A,Wrap.B(label,p)=>{unit};}}','T_GROUP_PAYLOAD']
];
