import pathlib,json,re
# Prospective full-family extension corpus. The subset census has completed.
s=pathlib.Path('shuf-source.xsh').read_text()
family=s[s.index('pure parse_wide_integer'):s.index('# Records of')]
decls=''.join(re.search(r'^type '+n+r' = .*$',s,re.M).group(0)+'\n' for n in ['WideDraw','WideSum'])
old=json.loads(pathlib.Path('preregistered-cases.json').read_text())
whole=[]
for c in old[:-1]:
 # Replace selected closed dependency prefix with the complete unchanged group.
 root=c['source'].index('pure main()')
 whole.append(dict(id='whole-'+c['id'],source=decls+'\n'+family+'\n'+c['source'][root:],expected=c['expected']))
pathlib.Path('full-family-cases.json').write_text(json.dumps(whole,indent=2)+'\n')
