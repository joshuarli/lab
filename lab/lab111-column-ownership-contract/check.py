import json,os,pathlib,signal,subprocess,time
P=pathlib.Path
w=P('lab111-composition')
tool=P.cwd()/'xsh-native-bUdNBQ/lean-upgrade-probe/full-x86-out/lean-4.37.1-linux/bin/lean'
name='attempt-2'
memory=lambda: int(next(x.split()[1] for x in P('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
samples=[memory()]
assert samples[0]>=1572864
argv=['nice','-n','10',str(tool),'-DwarningAsError=true',str(w/'Contract.lean')]
guard=None
start=time.monotonic()
with (w/(name+'.stdout')).open('xb') as out,(w/(name+'.stderr')).open('xb') as err:
 p=subprocess.Popen(argv,stdout=out,stderr=err,start_new_session=True,env={**os.environ,"LEAN_PATH":str(w.resolve())})
 while p.poll() is None:
  samples.append(memory())
  if samples[-1]<1572864:guard='memory'
  if time.monotonic()-start>60:guard=guard or 'timeout'
  if guard:
   try:os.killpg(p.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   break
  time.sleep(.05)
 rc=p.wait()
samples.append(memory())
(w/(name+'.status')).write_text(str(rc)+'\n')
(w/(name+'.guard.json')).write_text(json.dumps({'argv':argv,'guard':guard,'status':rc,'min_available_kib':min(samples),'samples':len(samples)},sort_keys=True)+'\n')
print((w/(name+'.stdout')).read_text(),end='')
print((w/(name+'.stderr')).read_text(),end='')
assert guard is None
raise SystemExit(rc)
