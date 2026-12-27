from pathlib import Path
import hashlib
expected='ok|'+Path('max-distance-expected.bin').read_bytes().hex()+'\n'
for mode in ('default','forced'):
    for arm in ('baseline','treatment'):
        p=Path(f'max-distance-{arm}-{mode}.out')
        assert p.read_text()==expected, (arm,mode)
        assert not Path(f'max-distance-{arm}-{mode}.err').read_bytes()
        print(arm,mode,hashlib.sha256(p.read_bytes()).hexdigest())
print('4 complete output-byte observations passed; no unexpected stderr')
