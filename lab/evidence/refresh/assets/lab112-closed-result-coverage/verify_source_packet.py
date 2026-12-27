"""Source-only verification; run no XSH or Rust source/binary."""
from pathlib import Path
import tempfile,subprocess,hashlib,json,sys,shutil
a=Path(__file__).resolve().parent
xsh=Path(sys.argv[1]).resolve(); sql=Path(sys.argv[2]).resolve()
p=a/'patches'; identities=json.loads((p/'source-identities.json').read_text())
P=identities['preimages']; Q=identities['postimage_sha256']
def digest(s):return hashlib.sha256(s).hexdigest()
def apply(work,name):
    patch=p/name
    subprocess.run(['git','apply','--check','--whitespace=error',str(patch)],cwd=work,check=True)
    subprocess.run(['git','apply','--whitespace=error',str(patch)],cwd=work,check=True)
    for path,h in Q[name].items():assert digest((work/path).read_bytes())==h,(path,name)
    subprocess.run(['git','apply','--reverse','--check',str(patch)],cwd=work,check=True)
    print(name,'check/apply/postimages/reverse-check PASS',digest(patch.read_bytes()))
def copy(work,source,paths):
    for path in paths:
        b=(source/path).read_bytes();sha=hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
        assert sha==P[path]['git_blob'] and digest(b)==P[path]['sha256'],path
        f=work/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
with tempfile.TemporaryDirectory(prefix='lab112-source-only-') as t:
    w=Path(t)/'xsh';w.mkdir(); v=Path(t)/'xsqlite';v.mkdir()
    # No shared working tree or source repository is modified.
    xp=set(Q['source.patch'])|set(Q['guide-correction.patch'])|{'docs/SPEC.md','src/sema/check/decl.rs'}
    sp=set(Q['xsqlite-three-callsites.patch'])
    copy(w,xsh,xp);copy(v,sql,sp)
    for d in (w,v):subprocess.run(['git','init','-q'],cwd=d,check=True)
    apply(w,'source.patch')
    apply(w,'guide-correction.patch')
    apply(w,'guide-experiment-after-correction.patch')
    apply(v,'xsqlite-three-callsites.patch')
    # Independently ensure only the selected two checker value routes changed,
    # no generic function, statement route, or earlier return inference code.
    for path,start,end in (
        ('src/sema/check/expr.rs','    pub(super) fn check_match_expr_arena(', '    fn check_unary_arena('),
        ('src/sema/check/stmt.rs','    fn check_tail_match_arena(', '    /// Whether a match scrutinee'),
    ):
        before=(xsh/path).read_text();after=(w/path).read_text()
        assert before[:before.index(start)]==after[:after.index(start)]
        assert before[before.index(end,before.index(start)):]==after[after.index(end,after.index(start)):]
        print(path,'untouched outside exact value route PASS')
    path='src/sema/check/pattern.rs'
    before=(xsh/path).read_text();after=(w/path).read_text()
    lo=after.index('    /// Closed error domain known before')
    hi=after.index('    /// A value-producing `match`',lo)
    assert after[:lo]+after[hi:]==before
    assert 'if self.canonical_error_family(family) != family' in after[lo:hi]
    assert after[lo:hi].count('if selected == family =>')==2
    print(path,'isolated helper insertion; canonical identity fail-closed guard PASS')
    assert (w/'docs/SPEC.md').read_bytes()==(xsh/'docs/SPEC.md').read_bytes()
    assert (w/'src/sema/check/decl.rs').read_bytes()==(xsh/'src/sema/check/decl.rs').read_bytes()
    print('spec and generic resolver untouched PASS')
    for path in sp:
        before=(sql/path).read_text(); after=(v/path).read_text()
        assert before.count('\n')-after.count('\n')==2,path
        print('caller',path,'exact two-line subtraction PASS')
# Reproduce detached diffs in a second scratch directory and compare everything.
with tempfile.TemporaryDirectory(prefix='lab112-reproduce-') as t:
    subprocess.run([sys.executable,str(a/'prepare_patches.py'),str(xsh),str(sql),t],check=True)
    for path in p.iterdir():assert path.read_bytes()==(Path(t)/path.name).read_bytes(),path
    print('all detached diffs and source identity manifest independently reproduced PASS')
