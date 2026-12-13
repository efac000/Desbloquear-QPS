"""Read-only signature coverage audit against an explicitly supplied local PE.
Reports counts and hash only; does not copy game code or validate ABI.
"""
from pathlib import Path
import hashlib
import re
import struct
import sys

def main():
    game=Path(sys.argv[1])
    root=Path(__file__).resolve().parents[2]
    b=game.read_bytes()
    pe=struct.unpack_from('<I',b,60)[0]
    assert b[:2]==b'MZ' and b[pe:pe+4]==b'PE\0\0'
    assert struct.unpack_from('<H',b,pe+4)[0]==0x8664
    n=struct.unpack_from('<H',b,pe+6)[0]
    o=pe+24+struct.unpack_from('<H',b,pe+20)[0]
    for i in range(n):
        a=o+i*40
        if b[a:a+8].rstrip(b'\0')==b'.text':
            vs,va,rs,rp=struct.unpack_from('<IIII',b,a+8)
            assert rp+min(vs,rs)<=len(b)
            text=b[rp:rp+min(vs,rs)]
            break
    else:
        raise RuntimeError('no .text')
    s=(root/'native_plugin/dinput8.cpp').read_text(encoding='utf8')
    s=re.sub(r'//[^\n]*|/\*.*?\*/','',s,flags=re.S)
    arrays={k:bytes(int(x,0) for x in re.findall(r'\b(?:0x[0-9A-Fa-f]+|[0-9]+)\b',v))
            for k,v in re.findall(r'constexpr\s+uint8_t\s+(\w+)\[\]\s*=\s*\{(.*?)\};',s,re.S)}
    masks={k:''.join(re.findall(r'"([x?]+)"',v))
           for k,v in re.findall(r'constexpr\s+char\s+(\w+)\[\]\s*=\s*((?:"[x?]+"\s*)+);',s)}
    print('EXE_SHA256',hashlib.sha256(b).hexdigest(),'TEXT',len(text),flush=True)
    calls=re.findall(r'Find(Masked)?PatternInText\(textStart, textSize, (\w+)(?:, (\w+))?, sizeof\(\2\)\)',s)
    assert len(calls)==25, 'review newly added or unparsed signatures'
    errors=0
    for typ,a,mask in calls:
        sig=arrays[a]
        m=masks[mask] if typ else 'x'*len(sig)
        assert len(m)==len(sig) and 'x' in m, a
        pat=b''.join(re.escape(bytes([v])) if m[i]=='x' else b'.' for i,v in enumerate(sig))
        hits=sum(1 for _ in re.finditer(b'(?='+pat+b')',text,re.S))
        print(a,hits,flush=True)
        errors+=hits!=1
    print('SIGNATURE_AUDIT',len(calls),'nonunique_or_missing',errors,flush=True)
    return int(errors!=0)
if __name__=='__main__':raise SystemExit(main())
