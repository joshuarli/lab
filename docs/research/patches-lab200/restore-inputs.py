"""Restore the three immutable V6 archive files from a local authorized Lab checkout.
Use an isolated packet copy; no fetch, model, sealed files or history changes.
The generated fixture/oracle/comparator bytes come from the separate frozen archive.
"""
import pathlib,subprocess,sys,hashlib
root=pathlib.Path(sys.argv[1]).resolve();dest=pathlib.Path('v6');dest.mkdir(exist_ok=True)
ref='3b859ad81cefc7c8b2f151c7d0b934f4772e47be'
blobs={'base.mjs':'4f1f2f87f285de9a9083ec53fe762279a90026ec','inferred.mjs':'4d8ff72677ef4b747afa6c69e9a7b1917ba89e12','guide.md':'6854d9ef489f1ab25bcb3058bc31eb0587b70c5a'}
for name,expected in blobs.items():
 b=subprocess.run(['git','-C',str(root),'show',ref+':docs/research/patches-lab166/'+name],check=True,stdout=subprocess.PIPE).stdout
 assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==expected
 (dest/name).write_bytes(b)
subprocess.run(['sha256sum','-c','INPUTS.sha256'],check=True)
