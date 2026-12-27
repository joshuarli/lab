from pathlib import Path
import json, subprocess,re
root=Path.cwd()
assets=root/'lab/evidence/refresh/assets/lab105-nominal-error-patterns'
f=assets/'fixtures'
decl='''use alpha as a
use beta as b
type Pair = {code: Int, note: Str}
error Local = Record(payload: Pair) | Other
pure one(flag: Int) -> Result[Int, a.Fault] {
  return Err(a.Fault.Shared(code: flag)) when flag <= 1
  return Err(a.Fault.Missing(message: "gone")) when flag == 2
  Ok(flag)
}
pure both(flag: Int) -> Result[Int, Union[a.Fault, b.Fault]] {
  return Err(a.Fault.Shared(code: flag)) when flag <= 1
  return Err(a.Fault.Missing(message: "gone")) when flag == 2
  return Err(b.Fault.Shared(detail: "bee")) when flag == 3
  return Err(b.Fault.Busy("busy")) when flag == 4
  Ok(flag)
}
pure local(flag: Bool) -> Result[Int, Local] {
  return Err(Local.Record(payload: Pair(code: 1, note: "note"))) when flag
  Err(Local.Other())
}
'''
(f/'alpha.xsh').write_text('export error Fault = Shared(code: Int) | Missing(message: Str) : NotFound\n')
(f/'beta.xsh').write_text('export error Fault = Shared(detail: Str) | Busy : Timeout\n')
(f/'common.inc').write_text(decl)
cases=[]
def case(name,typ,arms,want,status=2,mode='value'):
 body='pure classify(r: '+typ+') -> Str {\n  match r {\n'+arms+'\n  }\n}\n' if mode=='value' else 'proc show(r: '+typ+') [io] {\n  match r {\n'+arms+'\n  }\n}\n'
 (f/(name+'.xsh')).write_text(decl+body)
 cases.append(dict(name=name,expected=status,required=want,mode=mode))
single='Result[Int, a.Fault]'; union='Result[Int, Union[a.Fault, b.Fault]]'
full='''    Ok(_) => "ok"
    Err(a.Fault.Shared {code}) => f"a:{code}"
    Err(a.Fault.Missing {..}) => "missing"'''
case('p2-complete',single,full,'check.match-value-exhaustive')
case('p2-guard',single,full.replace('{code})','{code}) if code > 0'),'check.match-value-exhaustive')
case('p2-literal',single,full.replace('{code}) => f"a:{code}"','{code: 1}) => "one"'),'check.match-value-exhaustive')
case('p2-missing-variant',single,'\n'.join(full.splitlines()[:2]),'check.match-value-exhaustive')
case('p2-missing-ok',single,'\n'.join(full.splitlines()[1:]),'check.match-value-exhaustive')
case('p2-facet',single,full.replace('a.Fault.Missing {..}','is NotFound'),'check.match-value-exhaustive')
case('p2-residual-binder',single,full+'\n    Err(other) => other.message','',0)
case('p2-nested',single,'''    Ok(_) => "ok"
    Err(problem) => match problem {
      a.Fault.Shared {code} => f"a:{code}"
      a.Fault.Missing {..} => "missing"
    }''','',0)
case('p2-foreign',single,full.replace('a.Fault.Shared {code}) => f"a:{code}"','b.Fault.Shared {detail}) => detail'),'check.pattern-type')
case('p2-record-wild', 'Result[Int, Local]', '''    Ok(_) => "ok"
    Err(Local.Record {payload}) => payload.note
    Err(Local.Other) => "other"''','check.match-value-exhaustive')
case('p2-record-pattern','Result[Int, Local]', '''    Ok(_) => "ok"
    Err(Local.Record {payload: {code: 1, note}}) => note
    Err(Local.Other) => "other"''','check.match-value-exhaustive')
case('p2-alias',single,full.replace('a.Fault.Shared {code})','a.Fault.Shared {code} as same)').replace('f"a:{code}"','f"a:{code}:{same.message}"'),'check.match-value-exhaustive')
u=full+'''
    Err(b.Fault.Shared {detail}) => detail
    Err(b.Fault.Busy) => "busy"'''
case('p4-complete',union,u,'check.pattern-type')
case('p4-sibling-duplicate',union,u.replace('Err(b.Fault.Shared {detail}) => detail','Err(a.Fault.Shared {code}) => f"again:{code}"'),'check.pattern-type')
case('p4-missing-family',union,full,'check.pattern-type')
case('p4-missing-variant',union,'\n'.join(u.splitlines()[:-1]),'check.pattern-type')
case('p4-open','Result[Int, Error]',u,'check.match-value-exhaustive')
case('p4-nested',union,'''    Ok(_) => "ok"
    Err(problem) => match problem {
      left is a.Fault => match left {
        a.Fault.Shared {code} => f"a:{code}"
        a.Fault.Missing {..} => "missing"
      }
      right is b.Fault => match right {
        b.Fault.Shared {detail} => detail
        b.Fault.Busy => "busy"
      }
    }''','',0)
case('p4-bad-field',union,u.replace('b.Fault.Shared {detail}) => detail','b.Fault.Shared {code}) => f"{code}"'),'check.pattern-field')
case('p4-no-inferred',union,u.replace('a.Fault.Shared {code})','.Shared {code})'),'check.inferred-variant')
case('p4-foreign-family',union,u.replace('b.Fault.Busy','Local.Other'),'check.pattern-type')
case('statement-p2-partial',single,'    Err(a.Fault.Shared {code}) => print $code','',0,'statement')
case('statement-p4-reject',union,'    Err(a.Fault.Shared {code}) => print $code','check.pattern-type',2,'statement')
(f/'checks.json').write_text(json.dumps(cases,indent=2)+'\n')
# Existing runtime behavior only: nested value versus direct statement for one family,
# exact union type matches then independent nominal family pattern, with guards and aliases.
(f/'runtime.xsh').write_text(decl+'''pure nested(r: Result[Int, a.Fault]) -> Str {
  match r {
    Ok(v) => f"ok:{v}"
    Err(problem) => match problem {
      a.Fault.Shared {code} if code == 1 => f"special:{code}"
      a.Fault.Shared {code} => f"shared:{code}"
      is NotFound => "missing"
    }
  }
}
pure flat_statement(r: Result[Int, a.Fault]) -> Str {
  var label = "unmatched"
  match r {
    Ok(v) => label = f"ok:{v}"
    Err(a.Fault.Shared {code}) if code == 1 => label = f"special:{code}"
    Err(a.Fault.Shared {code}) => label = f"shared:{code}"
    Err(is NotFound) => label = "missing"
  }
  label
}
pure union_label(r: Result[Int, Union[a.Fault, b.Fault]]) -> Str {
  match r {
    Ok(v) => f"ok:{v}"
    Err(problem) => match problem {
      left is a.Fault => match left {
        a.Fault.Shared {code} => f"a:{code}"
        a.Fault.Missing {message} => f"a:{message}"
      }
      right is b.Fault => match right {
        b.Fault.Shared {detail} => f"b:{detail}"
        b.Fault.Busy => "b:busy"
      }
    }
  }
}
for i in [0, 1, 2, 3, 4, 5] {
  let from_nested = nested(one(i))
  let from_flat = flat_statement(one(i))
  assert from_nested == from_flat
  print f"{from_nested}|{union_label(both(i))}"
}
''')
(f/'runtime.expected').write_text('shared:0|a:0\nspecial:1|a:1\nmissing|a:gone\nok:3|b:bee\nok:4|b:busy\nok:5|ok:5\n')
# Current source census: exact matching lexical shapes only, not a parser or typed full audit.
sources={}
rows=[]
for repo in ('xld','xsqlite'):
 sr=root.parent/('lab105-'+repo+'-source')
 commit=subprocess.check_output(['git','-C',str(sr),'rev-parse','HEAD'],text=True).strip()
 ls=subprocess.check_output(['git','-C',str(sr),'ls-files','*.xsh'],text=True).splitlines()
 sources[repo]={'commit':commit,'files':{},'counts':{}}
 for group in ('src','tests'):
  selected=[p for p in ls if p.startswith(group+'/')]
  sources[repo]['files'][group]=len(selected)
  nest=one_n=union_n=0
  for p in selected:
   t=(sr/p).read_text()
   for m in re.finditer(r'Err\(([a-z_]+)\)\s*=>\s*(?:\{\s*)?match\s+\1\s*\{',t):
    nest+=1
    n=re.match(r'\s*((?:\w+\.)*(?:StatementFailure|DmlFailure)\.Failed)\s*\{',t[m.end():])
    if n:one_n+=1
    rows.append((repo,commit,p,t[:m.start()].count('\n')+1,n.group(1) if n else 'other'))
   union_n+=len(re.findall(r'Result\[[^\n]*Union\[',t))
  sources[repo]['counts'][group]=[nest,one_n,union_n]
(assets/'source-census.json').write_text(json.dumps(sources,indent=2)+'\n')
(assets/'source-sites.tsv').write_text('repo\tcommit\tfile\tline\tfirst_arm\n'+'\n'.join('\t'.join(map(str,r)) for r in rows)+'\n')
