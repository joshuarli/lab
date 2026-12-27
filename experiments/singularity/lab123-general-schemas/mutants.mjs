import fs from 'node:fs';import path from 'node:path';
const src=fs.readFileSync("pipeline.xsh","utf8");
const changes={
 "field-order":["field_value(stack[start+source],schema.fields[i].name)","field_value(stack[start+i],schema.fields[i].name)"],
 "projection":["read_field(stack[n - 1].fields[inst.data[0]])","read_field(stack[n - 1].fields[0])"],
 "nominal":["success(bool_value(left == right)) when op == \"==\"","success(bool_value({...left, payload_kind: \"\", variant: \"\"} == {...right, payload_kind: \"\", variant: \"\"})) when op == \"==\""],
 "propagate":["return FuelResult(success({...result, kind: fn.return_type}),remaining) unless result.present","let ignored = result.present"],
 "alias":["data[position] = stack[n - 1].integer","data[position] = stack[n - 1].integer\n      let prior = stack[n - 3].data\n      slots = [{...slot, fields: [if f.kind == \"List[Int]\" and f.data == prior { {...f, data: data} } else { f } for f in slot.fields]} for slot in slots]"],
 "verifier-identity":[" or stack[-1]!=all[row.arg].name",""],
 "verifier-error":["return false unless schemas.compatible_error(all,source.error,target.error)","let ignored = target.error"]
};
for(const [kind,[a,b]] of Object.entries(changes)){
 if(src.split(a).length!==2)throw Error('mutant preimage '+kind);
 const dir='mutant-'+kind;fs.mkdirSync(dir,{recursive:true});
 for(const file of ['schema','schemas','parser','function_parser','control_parser','lexer','numeric','runner','verifier_controls'])if(fs.existsSync(file+'.xsh'))fs.copyFileSync(file+'.xsh',path.join(dir,file+'.xsh'));
 fs.writeFileSync(path.join(dir,'pipeline.xsh'),src.replace(a,b));
}
