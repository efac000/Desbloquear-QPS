"""Report reproducibility differences without loading either DLL."""
from pathlib import Path
from struct import unpack_from

def sections(file):
    raw = Path(file).read_bytes()
    start, = unpack_from('<I', raw, 60)
    assert raw[start:start+4] == b'PE\0\0'
    n, = unpack_from('<H', raw, start+6)
    size, = unpack_from('<H', raw, start+20)
    off = start + 24 + size
    result = {'header':raw[:off+40*n]}
    for i in range(n):
        name, length, pos = unpack_from('<8s8xII',raw,off+i*40)
        result[name.rstrip(b'\0').decode('ascii')] = raw[pos:pos+length]
    return result

a=sections('bin64/dinput8.dll')
b=sections('.build/dinput8-built.dll')
for name in sorted(a.keys() | b.keys()):
    x,y = a.get(name,b''), b.get(name,b'')
    indices = [i for i,(m,n) in enumerate(zip(x,y)) if m!=n]
    print(name,len(x),len(y),len(indices),indices[:8])
    if indices:
        k=indices[0]
        print('first bytes',x[k:k+16].hex(),y[k:k+16].hex())
