def numeric_tokens: [.tokens[] | select(.[0] == 3 or .[0] == 4 or .[0] == 5)];
def numeric_diagnostics: [.diagnostics[] | select(.[0] == "lex.invalid-octal" or .[0] == "lex.invalid-float")];
def project($r; $nums; $diags; $group): {
  name:$r.name, group:$group, source:$r.source,
  numbers: [$nums[] | .[0] as $tag | .[2] as $start | .[3] as $end |
    {tag:$tag,start:$start,end:$end,diagnostics:[$diags[] | select(.[1] == $start) | {code:.[0],start:.[1],end:.[2]}]}],
  unpaired: ([$diags[] as $diag | select(($nums|any(.[2] == $diag[1]))|not) | $diag] | length)
};
foreach inputs as $r ({ordinary:0,mutation:0,output:null};
  ($r|numeric_tokens) as $nums |
  if $r.refused then .output={selected:false,reason:"refused"}
  elif ($r.source|utf8bytelength)>262144 then .output={selected:false,reason:"oversize"}
  elif ($nums|length)==0 then .output={selected:false,reason:"no-numeric"}
  else
    ($r|numeric_diagnostics) as $diags |
    if ($r.name|test("^(number-edge:|edge:|literal-edge:|spec-edge:|doc-edge:)")) then
      .output={selected:true,case:project($r;$nums;$diags;"edge")}
    elif ($r.name|startswith("pair:")) then
      .output={selected:true,case:project($r;$nums;$diags;"pair")}
    elif ($r.name|endswith(".xsh")) and .ordinary < 64 then
      .ordinary += 1 | .output={selected:true,case:project($r;$nums;$diags;"ordinary")}
    elif $r.name=="core/lib/awk.xsh" then
      .output={selected:true,case:project($r;$nums;$diags;"explicit-awk")}
    elif ($r.name|endswith(".xsh~0")) and .mutation < 64 then
      .mutation += 1 | .output={selected:true,case:project($r;$nums;$diags;"mutation")}
    else .output={selected:false,reason:"unselected"}
    end
  end;
  .output)
