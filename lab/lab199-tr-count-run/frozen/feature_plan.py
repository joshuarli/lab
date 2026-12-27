from pathlib import Path
import json
out=Path(__file__).resolve().parent
cases=[]
def add(id,source,expected=None,oracle='success'):
 cases.append(dict(id=id,source=source,expected=expected,oracle=oracle))
def m(id,body,expected=None,oracle='success',prefix='',type='Int'):
 add(id,prefix+'pure main() -> '+type+' {\n  '+body+'\n}\nprint main()\n',expected,oracle)
count='type Count = {major: Int, minor: Int}\n'
run=count+'type Run = {byte: Int, count: Count, character_class: Str}\n'
m('leaf-count','let c: Count = {major: 1, minor: 2}\n  c.major+c.minor',3,prefix=count)
m('nested-field','let item: Run = {byte: 2, count: {major: 3, minor: 4}, character_class: "alpha"}\n  item.count.major+item.count.minor',7,prefix=run)
m('nested-pass-chain','let item: Run = {byte: 2, count: {major: 3, minor: 4}, character_class: "alpha"}\n  get(item).minor',4,prefix=run+'pure get(item: Run) -> Count { item.count }\n')
m('list-record-parameter','let q: List[Run] = [{byte: 2, count: {major: 3, minor: 4}, character_class: ""}]\n  first(q)',4,prefix=run+'pure first(q: List[Run]) -> Int { q[0].count.minor }\n')
m('list-record-empty','let q: List[Run] = []\n  q.len()',0,prefix=run)
m('record-constant','ZERO.major+ZERO.minor',0,prefix=count+'const ZERO = {major: 0, minor: 0}\n')
m('constant-ordinary','TWO+1',3,prefix='const TWO = 2\n')
m('record-equality','let a: Count = {major: 1, minor: 2}\n  let b: Count = {major: 1, minor: 2}\n  a==b',True,prefix=count,type='Bool')
m('record-inequality','let a: Count = {major: 1, minor: 2}\n  let b: Count = {major: 1, minor: 3}\n  a==b',False,prefix=count,type='Bool')
m('int-if-expression','let n = if true { 1 } else { 2 }\n  n',1)
m('int-if-expression-false','let n = if false { 1 } else { 2 }\n  n',2)
m('typed-tail-if-else-if','if false { -1 } else if true { 0 } else { 1 }',0,prefix=count)
m('list-iteration','var n = 0\n  for i in [1, 2, 3] { n += i }\n  n',6)
m('list-negative-index','let q: List[Int] = [1,2,3]\n  q[-1]',3)
m('record-list-iteration','var n = 0\n  let rs: List[Run] = [{byte: 1, count: {major: 0, minor: 3}, character_class: ""}, {byte: 2, count: {major: 0, minor: 4}, character_class: ""}]\n  for item in rs { n += item.count.minor }\n  n',7,prefix=run)
m('record-list-negative-index','let rs: List[Run] = [{byte: 1, count: {major: 0, minor: 3}, character_class: ""}, {byte: 2, count: {major: 0, minor: 4}, character_class: ""}]\n  rs[-1].count.minor',4,prefix=run)
# Source type obligations, independently checker-only: no malformed programs executed.
m('nested-field-wrong-kind','let item: Run = {byte: 2, count: {major: 3, minor: false}, character_class: ""}\n  item.count.major',oracle='refuse',prefix=run)
m('nested-field-missing','let item: Run = {byte: 2, count: {major: 3}, character_class: ""}\n  item.count.major',oracle='refuse',prefix=run)
m('record-list-wrong-element','let q: List[Run] = [{major: 0, minor: 2}]\n  q.len()',oracle='refuse',prefix=run)
m('field-name-miss','let item: Run = {byte: 2, count: {major: 3, minor: 4}, character_class: ""}\n  item.count.other',oracle='refuse',prefix=run)
m('conditional-wrong-kind','let n: Int = if true { 1 } else { "bad" }\n  n',oracle='refuse')
m('constant-field-wrong','ZERO.other',oracle='refuse',prefix=count+'const ZERO = {major: 0, minor: 0}\n')
m('distinct-shape-nominal','let a: Other = {major: 3, other: 4}\n  get(a)',oracle='refuse',prefix=count+'type Other = {major: Int, other: Int}\npure get(a: Count) -> Int { a.minor }\n')
# Distinct same shape names: do not assume nominal identity semantics; checker-only observation, then classify according to actual source semantics.
m('same-shape-alias-observe','let a: Other = {major: 3, minor: 4}\n  get(a)',oracle='checker-observe',prefix=count+'type Other = {major: Int, minor: Int}\npure get(a: Count) -> Int { a.minor }\n')
# Ordinary well-typed runtime boundary; oracle message/fault class checked at actual product.
m('empty-list-index','let q: List[Int] = []\n  q[-1]',oracle='runtime')
m('record-empty-list-index','let q: List[Run] = []\n  q[-1].byte',oracle='runtime',prefix=run)
(out/'features.json').write_text(json.dumps(cases,indent=2)+'\n')
