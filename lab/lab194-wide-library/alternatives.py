import json,pathlib,re
wc=pathlib.Path('wc-source.xsh').read_text()
tr=pathlib.Path('tr-source.xsh').read_text()
def fn(s,n):return re.search(r'^pure '+n+r'\(.*?^\}\n',s,re.M|re.S).group(0)
def decl(s,k,n):return re.search(r'^'+k+' '+n+r' = .*$',s,re.M).group(0)+'\n'
wc_body=decl(wc,'type','Decoded')+'\n'.join(fn(wc,n) for n in ('continuation','byte_in_range','sequence_width','decode'))
wc_src=wc_body+'\npure main() -> Bool {\n  let x = decode(b"A\\xffB")\n  x.clean == "AB" and x.marked == "AXB"\n}\nprint main()\n'
tr_body=decl(tr,'type','Count')+decl(tr,'type','Run')+decl(tr,'const','ZERO')+'\n'.join(fn(tr,n) for n in ('compare','add','subtract','total','contains','value_at'))
tr_src=tr_body+'\npure main() -> Count {\n  total([{byte: 65, count: {major: 0, minor: 999999999}, character_class: ""}, {byte: 66, count: {major: 0, minor: 2}, character_class: ""}])\n}\nprint (json.encode(main())?)\n'
pathlib.Path('alternative-cases.json').write_text(json.dumps([dict(id='wc-utf8-decode-closure',source=wc_src,expected=True),dict(id='tr-count-run-closure',source=tr_src,expected=dict(major=1,minor=1))],indent=2)+'\n')
