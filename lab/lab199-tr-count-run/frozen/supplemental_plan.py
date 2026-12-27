from pathlib import Path
import json,re
out=Path(__file__).resolve().parent
s=(out/'tr-source.xsh').read_text()
def fn(n):return re.search(r'^pure '+n+r'\(.*?^\}\n',s,re.M|re.S).group(0)
count='type Count = {major: Int, minor: Int}\n'
run=count+'type Run = {byte: Int, count: Count, character_class: Str}\n'
cases=[]
def m(id,body,expected=None,oracle='success',prefix='',type='Int'):
 cases.append(dict(id=id,source=prefix+'pure main() -> '+type+' {\n  '+body+'\n}\n'+('print (json.encode(main())?)\n' if type=='Count' else 'print main()\n'),expected=expected,oracle=oracle))
literal='{major: 3, minor: 4}'
m('flat-contextual-read',f'sum({literal})',7,prefix=count+'pure sum(a: Count) -> Int {\n  a.major + a.minor\n}\n')
m('typed-local-annotation-alone','let n: Int = 3\n  n',3)
m('unannotated-local-control','let n = 3\n  n',3)
m('flat-contextual-structural-eq',f'eq({literal}, {literal})',True,prefix=count+'pure eq(a: Count, b: Count) -> Bool {\n  a == b\n}\n',type='Bool')
m('flat-contextual-structural-neq',f'eq({literal}, {{major: 3, minor: 5}})',False,prefix=count+'pure eq(a: Count, b: Count) -> Bool {\n  a == b\n}\n',type='Bool')
m('same-shape-contextual-assign',f'get(other({literal}))',4,prefix=count+'type Other = {major: Int, minor: Int}\npure other(a: Other) -> Other {\n  a\n}\npure get(a: Count) -> Int {\n  a.minor\n}\n')
m('nested-read-only','get({byte: 2, count: {major: 3, minor: 4}, character_class: ""})',4,prefix=run+'pure get(item: Run) -> Int {\n  item.count.minor\n}\n')
m('list-flat-record-only',f'first([{literal}])',4,prefix=count+'pure first(q: List[Count]) -> Int {\n  q[0].minor\n}\n')
m('list-frame-known-int','first([3,4])',3,prefix='pure first(q: List[Int]) -> Int {\n  q[0]\n}\n')
m('negative-index-known-int','last([3,4])',4,prefix='pure last(q: List[Int]) -> Int {\n  q[-1]\n}\n')
m('empty-index-known-int','last([])',oracle='runtime',prefix='pure last(q: List[Int]) -> Int {\n  q[-1]\n}\n')
m('list-iteration-known-int','sum([1,2,3])',6,prefix='pure sum(q: List[Int]) -> Int {\n  var n = 0\n  for i in q { n += i }\n  n\n}\n')
m('actual-compare-alone',f'compare({literal}, {literal})',0,prefix=count+fn('compare'))
m('actual-subtract-alone',f'subtract({{major: 1, minor: 0}}, {{major: 0, minor: 1}})',dict(major=0,minor=999999999),prefix=count+fn('subtract'),type='Count')
m('actual-add-positive-control',f'add({literal}, {literal})',dict(major=6,minor=8),prefix=count+fn('add'),type='Count')
(out/'supplemental.json').write_text(json.dumps(cases,indent=2)+'\n')
