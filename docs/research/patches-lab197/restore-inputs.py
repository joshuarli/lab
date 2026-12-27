"""Restore only exact already archived source paths from an authorized Lab checkout.
No network, no sealed tasks, no Git history rewrite, no execution of source.
Run from a private copy of the LAB197 packet with the Lab checkout path argument.
"""
import base64,gzip,hashlib,json,pathlib,subprocess,sys
root=pathlib.Path(sys.argv[1]).resolve(); here=pathlib.Path('.').resolve()
def write_exact(local,ref,remote,blob=None):
 b=subprocess.run(['git','-C',str(root),'show',ref+':'+remote],check=True,stdout=subprocess.PIPE).stdout
 if blob is not None: assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==blob,remote
 p=here/local;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
for f in json.load(open('remote-sources.json')):write_exact(f['local'],f['ref'],f['path'],f['blob'])
for name in ['base.mjs','inferred.mjs','guide.md']:
 write_exact('v6/'+name,'3b859ad81cefc7c8b2f151c7d0b934f4772e47be','docs/research/patches-lab166/'+name)
for d in ['graph','catalog']:
 for p in (here/d).glob('*.gz.base64'):
  (p.parent/p.name.removesuffix('.gz.base64')).write_bytes(gzip.decompress(base64.b64decode(p.read_bytes())))
subprocess.run(['sha256sum','-c','INPUTS.sha256'],check=True)
