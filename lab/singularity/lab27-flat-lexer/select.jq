def numeric_diag: .[0] == "lex.invalid-octal" or .[0] == "lex.invalid-float";
def supported_tag: (.[0] < 6 or .[0] > 13) and (.[0] < 29 or .[0] > 31);
def project($r; $ord; $group): {
  ordinal:$ord, name:$r.name, group:$group, source:$r.source,
  eligible: (($r.refused|not) and ($r.tokens|all(supported_tag)) and ($r.continuations|length==0) and ($r.diagnostics|all(numeric_diag))),
  expected: [$r.tokens[] | {tag:.[0],keyword:.[1],start:.[2],end:.[3]}],
  diagnostics: [$r.diagnostics[] | select(numeric_diag) | {code:.[0],start:.[1],end:.[2]}]
};
foreach inputs as $r ({ordinal:-1,ordinary:0,mutation:0,output:null};
  .ordinal += 1 |
  if ($r.source|utf8bytelength)>262144 then .output={selected:false,reason:"oversize"}
  elif ($r.name|test("^(number-edge:|edge:|literal-edge:|spec-edge:|doc-edge:)")) then .output={selected:true,case:project($r;.ordinal;"edge")}
  elif ($r.name|test("^nested-(fmt|command):")) then .output={selected:true,case:project($r;.ordinal;"nested")}
  elif ($r.name|startswith("pair:")) then .output={selected:true,case:project($r;.ordinal;"pair")}
  elif ($r.name|endswith(".xsh")) and .ordinary < 64 then .ordinary += 1 | .output={selected:true,case:project($r;.ordinal;"ordinary")}
  elif $r.name == "core/lib/awk.xsh" then .output={selected:true,case:project($r;.ordinal;"explicit-awk")}
  elif ($r.name|endswith(".xsh~0")) and .mutation < 64 then .mutation += 1 | .output={selected:true,case:project($r;.ordinal;"mutation")}
  else .output={selected:false,reason:"unselected"}
  end;
  .output)
