#!/usr/bin/env python3
"""LAB205 supplement: compile-only the exact common compiler, never target execution."""
import base64, hashlib, json, os, pathlib, resource, signal, subprocess, sys, time

root=pathlib.Path(sys.argv[1]).resolve()
binary=pathlib.Path(sys.argv[2]).resolve()
out=pathlib.Path(sys.argv[3]).resolve()
pins={
  "control_parser.xsh": "ea05214e8dfe68ab648487c918065ef08550fc6d",
  "function_parser.xsh": "68a65a9ae42db5f08b90efc6fe02bb20e77720ec",
  "lexer.xsh": "4a829353d121d262f9e1ef5dd7409f621fc5b72c",
  "numeric.xsh": "0ee40dd5bc3c4d67865d0a845375323c43d79311",
  "parser.xsh": "0414ad2cc87e1f18d4ae54f3bbe63574e0c3e255",
  "pipeline.xsh": "351c77e69bb02d634e01b6ca845659216ffc603f",
  "schemas.xsh": "0a30eece287ef6b64db4ac816876d0e7c937e361",
  "family_census.xsh": "91a84ff356670216b4973564d0d48c4263ce4975"
}
sha=lambda b: hashlib.sha256(b).hexdigest()
blob=lambda b: hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
for name, expected in pins.items():
    assert blob((root/name).read_bytes())==expected, name
assert sha((binary/"xsh").read_bytes())=="67754c13171c69f9c400c0a4bf7a1fd31cb21b740bc180bd851cbd5b2d93c75d"
assert sha((binary/"xsht").read_bytes())=="07bf3fba9a1a14a4ba398d06ae77c4a4a26284f6e99fe10d92cece77516520d9"
assert sha((root/"cases.json").read_bytes())=="a48643cdb5b36c7541b7c5732094c49d998029f095a22df13d4f7a67af14f416"
rows=json.loads((root/"cases.json").read_bytes())
assert [x["id"] for x in rows]==["owned:empty","owned:valid-mixed","owned:invalid-between"]
for x in rows:
    src=x["source"].encode()
    observer=b"print(json.encode(main())?)\n"
    assert src.endswith(observer) and sha(src)==x["census_source_sha256"]
    assert sha(src[:-len(observer)])==x["lab205_wrapper_sha256"]

def avail():
    return int(next(line.split()[1] for line in pathlib.Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemAvailable:")))

def limits():
    resource.setrlimit(resource.RLIMIT_AS,(1536*1024**2,1536*1024**2))
    resource.setrlimit(resource.RLIMIT_FSIZE,(4*1024**2,4*1024**2))

out.mkdir(mode=0o700)
records=[]
for route in ("normal","forced"):
    home=out/route
    home.mkdir(mode=0o700)
    env={"PATH":"/usr/bin:/bin","HOME":str(home),"XDG_CACHE_HOME":str(home),"TMPDIR":str(home),"LC_ALL":"C.UTF-8","XSH_PREPARED_CACHE":"off"}
    if route=="forced": env["XSH_INTERNAL_TEST_FORCE_FRAMES"]="1"
    start=time.monotonic()
    low=avail()
    assert low>=1536*1024, "resource hold"
    args=["family_census.xsh","--","cases.json"]
    guard=None
    with (home/"stdout").open("wb") as so,(home/"stderr").open("wb") as se:
        child=subprocess.Popen([str(binary/"xsh")]+args,cwd=root,env=env,stdout=so,stderr=se,stdin=subprocess.DEVNULL,start_new_session=True,preexec_fn=limits)
        while child.poll() is None:
            low=min(low,avail())
            if low<1536*1024 or time.monotonic()-start>90:
                guard="memory" if low<1536*1024 else "duration"
                try: os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError: pass
                break
            time.sleep(0.2)
        rc=child.wait(timeout=10)
    stdout=(home/"stdout").read_bytes()
    stderr=(home/"stderr").read_bytes()
    records.append({"route":route,"program":"xsh","args":args,"status":rc,"guard":guard,"min_available_kib":low,"stdout_b64":base64.b64encode(stdout).decode(),"stderr_b64":base64.b64encode(stderr).decode(),"stdout_sha256":sha(stdout),"stderr_sha256":sha(stderr)})
    (out/"receipts.json").write_text(json.dumps(records,indent=2)+"\n")
    if rc!=0 or guard or stderr:
        raise SystemExit("HOLD: child failure or guard; raw retained")
    outputs=[json.loads(line) for line in stdout.splitlines()]
    assert len(outputs)==len(rows) and [x["id"] for x in outputs]==[x["id"] for x in rows]
    # Never run target IR, even if admitted unexpectedly.
    for x in outputs:
        p=x["program"]
        assert type(p["admitted"]) is bool and type(p["reason"]) is str
        if not p["admitted"]: assert p["reason"] and p["functions"]==[] and p["schemas"]==[] and p["observer"]==""
if records[0]["stdout_b64"]!=records[1]["stdout_b64"]:
    raise SystemExit("HOLD: route difference; raw retained")
print(json.dumps({"status":"PASS: census receipt equality only","children":2,"target_executions":0,"cases":[{"id":x["id"],"admitted":x["program"]["admitted"],"reason":x["program"]["reason"]} for x in outputs]}))
