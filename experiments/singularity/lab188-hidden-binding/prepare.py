from pathlib import Path
import hashlib,json,sys
old,out=map(Path,sys.argv[1:])
out.mkdir(exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha((old/"manifest.json").read_bytes())=="3f83463ff7247948dbf4baaef30ad605c59803216b264470a44f518bf27bc925"
m=json.loads((old/"manifest.json").read_text());seeds=m["seeds"]
N=64;expected=(json.dumps([s+N for s in seeds],separators=(",",":"))+"\n").encode()
assert expected==b"[33,64,65,81,1064]\n"
variants={};order=[]
target=b"let lab_capture_trigger: Int = 0\n"
for w in (0,64,256):
    for owner in ("R","S"):
        tag=f"{owner}I{w:03d}";v=m["variants"][tag];b=(old/tag/"entry.xsh").read_bytes()
        assert sha(b)==v["files"]["entry.xsh"]["sha256"] and len(b)==v["files"]["entry.xsh"]["bytes"]
        assert b.startswith(target)
        prefix,body=b[len(target):].split(b"\npure f",1)
        body=b"pure f"+body
        lines=body.splitlines(keepends=True)
        assert lines[-2].startswith(b"let result = [") and lines[-1]==b"print (json.encode(result)?)\n" and lines[-3]==b"\n"
        funcs=b"".join(lines[:-2])
        list_expr=lines[-2][len(b"let result = "):-1]
        output=b"print (json.encode("+list_expr+b")?)\n"
        assert prefix.count(b"let lab_pad_")==w and prefix.count(b"\n")==w
        assert funcs.count(b"pure f")==v["static_helper_declarations"] and funcs.count(b"  v = v + 1\n")==v["static_updates"]
        assert funcs.count(b"  v = f")==64 and output.count(b"run_value(")==5
        assert target+prefix+b"\n"+funcs+b"let result = "+list_expr+b"\nprint (json.encode(result)?)\n"==b
        for placement in ("E","L"):
            code=prefix+(target if placement=="E" else b"")+b"\n"+funcs+(target if placement=="L" else b"")+output
            assert code.count(target)==1 and code.count(b"lab_capture_trigger")==1
            assert code.count(b"let lab_pad_")==w and code.count(b"lab_pad_")==w
            assert b"let result =" not in code and code.count(b"var lab_")==0
            assert code.count(b"pure f")==v["static_helper_declarations"] and code.count(b"pure run_value(")==1
            assert code.count(b"  v = f")==64 and code.count(b"  v = v + 1\n")==v["static_updates"]
            assert code.count(b"run_value(")==6 and code.endswith(output)
            id=f"{owner}{placement}{w:03d}";d=out/id;d.mkdir();(d/"entry.xsh").write_bytes(code)
            variants[id]={"N":N,"owner_shape":owner,"placement":placement,"visible_width_padding":w,"static_helper_declarations":v["static_helper_declarations"],"declared_functions":v["declared_functions"],"static_updates":v["static_updates"],"dynamic_updates_per_seed":N,"direct_helper_call_sites":64,"root_inert_declarations":w+1,"actual_unused_names":w+1,"function_bytes_sha256":sha(funcs),"output_bytes_sha256":sha(output),"files":{"entry.xsh":{"sha256":sha(code),"bytes":len(code)}},"expected_stdout":expected.decode(),"expected_stdout_sha256":sha(expected),"expected_stdout_bytes":len(expected)}
            order.append(id)
        e=(out/f"{owner}E{w:03d}"/"entry.xsh").read_bytes();l=(out/f"{owner}L{w:03d}"/"entry.xsh").read_bytes()
        assert len(e)==len(l) and e.replace(target,b"",1)==l.replace(target,b"",1)
assert len(order)==12
(out/"manifest.json").write_text(json.dumps({"parent_manifest":sha((old/"manifest.json").read_bytes()),"seeds":seeds,"order_A":order,"order_B":list(reversed(order)),"variants":variants},indent=2)+"\n")
print(sha((out/"manifest.json").read_bytes()))
