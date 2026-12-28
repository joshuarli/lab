from pathlib import Path
import hashlib, json, os, re, resource, shutil, subprocess

p = Path(__file__).resolve().parent
b = p.parent / 'xsh-release34d13701-shared'
e = p / 'evidence'
sha = lambda data: hashlib.sha256(data).hexdigest()
for mf in ('INPUTS.sha256', 'TOOLCHAIN.sha256', 'CONTROLLER.sha256'):
    for line in (p / mf).read_text().splitlines():
        h, file = line.split('  ', 1)
        assert sha((p / file).read_bytes()) == h, file
assert not e.exists()
e.mkdir()
home, tmp = e / 'home', e / 'tmp'
home.mkdir()
tmp.mkdir()
base = {'PATH': '/usr/bin:/bin', 'HOME': str(home), 'TMPDIR': str(tmp),
        'LC_ALL': 'C.UTF-8', 'XSH_PREPARED_CACHE': 'off'}

def caps():
    resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1024**2, 1024**2))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

def child(stem, argv, route='default'):
    mem = int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines()
                   if x.startswith('MemAvailable:')))
    assert mem >= 1536 * 1024
    assert shutil.disk_usage(p).free >= 64 * 1024**2
    env = base.copy()
    if route == 'forced':
        env['XSH_INTERNAL_TEST_FORCE_FRAMES'] = '1'
    argv = list(map(str, argv))
    rec = dict(command=argv, env=env, status='started',
               wall_seconds=5, AS=1024**3, FSIZE=1024**2)
    receipt = e / (stem + '.json')
    receipt.write_text(json.dumps(rec, indent=2)+'\n')
    with (e/(stem+'.stdout')).open('xb') as o, (e/(stem+'.stderr')).open('xb') as err:
        try:
            rc = subprocess.run(argv, cwd=p, env=env, stdout=o, stderr=err,
                                preexec_fn=caps, timeout=5).returncode
        except subprocess.TimeoutExpired:
            rc = 'timeout'
    out = (e/(stem+'.stdout')).read_bytes()
    err = (e/(stem+'.stderr')).read_bytes()
    rec.update(status=rc, stdout_sha256=sha(out), stderr_sha256=sha(err))
    receipt.write_text(json.dumps(rec, indent=2)+'\n')
    print(stem, rc, sha(out), sha(err), flush=True)
    return rc, out, err

for tool in ('xsh', 'xsht'):
    rc, out, err = child(tool+'-version', [b/tool, '--version'])
    assert rc == 0 and b'34d13701b43f9850420efc98e68b0f87bec74565' in out and not err
for name, want in json.loads((p/'EXPECTED.json').read_text()).items():
    source = p/(name+'.xsh')
    prior = None
    for route in ('default','forced'):
        tag = name+'.'+route
        rc, out, err = child(tag+'.check', [b/'xsht', 'check', '--format', 'json', source], route)
        assert rc == 0 and not out and re.fullmatch(rb'xsht check: 1 file in [^\n]+\n', err), (tag, rc, out, err)
        actual = child(tag+'.run', [b/'xsh', source], route)
        rc, out, err = actual
        assert rc == want['status'] and out == want['stdout'].encode(), (tag, actual)
        if want['stderr'] == 'empty':
            assert not err, (tag, err)
        else:
            marker = ('at '+str(source)+':'+want['primary_span']).encode()
            assert b'err: division-by-zero: division by zero' in err, (tag, err)
            assert marker in err.splitlines(), (tag, err)
            assert want['source_line'].encode() in err, (tag, err)
        if prior is not None:
            assert actual == prior, (tag, actual, prior)
        prior = actual
print('PASS all three exact shallow ordinary controls, both routes', flush=True)
