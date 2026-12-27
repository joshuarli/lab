import pathlib,subprocess,sys,os,time,json
mode,tag,*cmd=sys.argv[1:]; env=os.environ.copy()
env['XSH_PREPARED_CACHE']='off'
if mode=='forced':env['XSH_INTERNAL_TEST_FORCE_FRAMES']='1'
else:env.pop('XSH_INTERNAL_TEST_FORCE_FRAMES',None)
peak=0;limit=60;start=time.monotonic()
out=pathlib.Path(tag+'.jsonl').open('w');err=pathlib.Path(tag+'.err').open('w')
p=subprocess.Popen(cmd,env=env,stdout=out,stderr=err)
reason=''
while p.poll() is None:
 try:
  raw=pathlib.Path(f'/proc/{p.pid}/status').read_text()
  rss=int(next(x for x in raw.splitlines() if x.startswith('VmRSS:')).split()[1]);peak=max(peak,rss)
 except (OSError,StopIteration):pass
 if peak>1024*1024 or time.monotonic()-start>limit:
  reason='rss' if peak>1024*1024 else 'timeout';p.kill();break
 time.sleep(.01)
rc=p.wait();out.close();err.close()
print(json.dumps(dict(tag=tag,rc=rc,peak_sample_rss_kib=peak,stop=reason)))
sys.exit(rc if rc>=0 else 128-rc)
