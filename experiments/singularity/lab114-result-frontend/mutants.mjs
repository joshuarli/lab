import fs from 'node:fs';import path from 'node:path';
const src=fs.readFileSync('pipeline.xsh','utf8');
const changes={
 'propagate':['return FuelResult(success(result), remaining) unless result.present','let ignored = result.present'],
 'message':['result_err(stack[n - 1].data)','result_err([65])'],
 'tag':['Value(kind: "Result[Int]", integer: 0, boolean: false, data:, present: false)','Value(kind: "Result[Int]", integer: 0, boolean: false, data:, present: true)'],
 'status':['stack[n - 1].present == (op == "result-is-ok")','stack[n - 1].present != (op == "result-is-ok")'],
 'break':['instruction("jump", code.len() + suffix - i)','instruction("jump", 1)'],
 'verifier':['return false when op == "result-try" and fn.return_type != "Result[Int]"','let erased_check = fn.return_type'],
};
for(const [kind,[a,b]] of Object.entries(changes)){
 if(src.split(a).length!==2)throw Error('mutant preimage '+kind);
 const dir='mutant-'+kind;fs.mkdirSync(dir,{recursive:true});
 for(const file of ['parser','function_parser','control_parser','lexer','numeric','runner','verifier_controls'])fs.copyFileSync(file+'.xsh',path.join(dir,file+'.xsh'));
 fs.writeFileSync(path.join(dir,'pipeline.xsh'),src.replace(a,b));
}
