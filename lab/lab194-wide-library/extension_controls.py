import json,pathlib
a=json.loads(pathlib.Path('full-family-cases.json').read_text())
controls=[]
def add(id,fromid,old,new):
 orig=next(x for x in a if x['id']==fromid)
 assert orig['source'].count(old)==1,(id,old)
 controls.append(dict(id=id,source=orig['source'].replace(old,new),expected=False))
add('whole-negative-parse-overflow-nonnull','whole-parse-\'18446744073709551616\'','parse_wide_integer("18446744073709551616") == null','parse_wide_integer("18446744073709551616") == [0, 0, 0, 0, 0, 0, 0, 0]')
add('whole-negative-parse-leadingzero','whole-parse-\'0001\'','parse_wide_integer("0001") == [0, 0, 0, 0, 0, 0, 0, 1]','parse_wide_integer("0001") == [0, 0, 0, 0, 0, 0, 0, 2]')
add('whole-negative-decimal-max','whole-decimal-18446744073709551615','== "18446744073709551615"','== "18446744073709551614"')
add('whole-negative-decimal-zero','whole-decimal-0','== "0"','== ""')
pathlib.Path('extension-controls.json').write_text(json.dumps(controls,indent=2)+'\n')
