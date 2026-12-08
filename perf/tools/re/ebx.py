"""Eboot reverse-engineering helpers (strings, SCE relocation xrefs, Thumb disassembly with import names).
Env: EBOOT=path/to/eboot.bin, STUBS=stubs.json (from imports.py), VITASDK for NID names. Needs capstone, pyyaml."""
# eboot xref helper: strings, reloc xrefs, thumb disasm
import struct, sys, bisect, collections
from capstone import *
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from make_bench_vpk import unpack
EBOOT=os.environ.get('EBOOT','eboot.bin')   # the decrypted-format (FSELF) eboot.bin from the VPK
SEG=[bytes(s) for s in unpack(open(EBOOT,'rb').read())[2]]
BASE=[0x81000000,0x819f0000]
T=SEG[0]
def rd(va,n):
    for b,s in zip(BASE,SEG):
        if b<=va<b+len(s): return s[va-b:va-b+n]
def cstr(va):
    for b,s in zip(BASE,SEG):
        if b<=va<b+len(s): i=va-b; return s[i:s.index(b'\0',i)].decode('latin1')
def relocs():
    r=SEG[2]; out=[]
    for k in range(0,len(r),12):
        w0,add,off=struct.unpack_from('<3I',r,k)
        fmt=w0&0xf; symseg=(w0>>4)&0xf; code=(w0>>8)&0xff; datseg=(w0>>16)&0xf; code2=(w0>>20)&0xff; dist2=(w0>>28)&0xf
        assert fmt==0
        tgt=BASE[symseg]+add; loc=BASE[datseg]+off
        out.append((loc,tgt,code))
        if code2: out.append((loc+dist2*2,tgt,code2))
    return out
R=relocs()
X=collections.defaultdict(list)
for loc,tgt,code in R: X[tgt].append((loc,code))
def find_str(s):
    b=s.encode()+b'\0'; res=[]
    for base,seg in zip(BASE,SEG[:2]):
        i=seg.find(b)
        while i>=0:
            if i==0 or seg[i-1]==0: res.append(base+i)
            i=seg.find(b,i+1)
    return res
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB); md.detail=False
def dis(va,n=40):
    i=va-BASE[0]
    for ins in md.disasm(T[i:i+n*4],va):
        print(f'{ins.address:08x}: {ins.mnemonic:8} {ins.op_str}')
        n-=1
        if n<=0: break
def func_start(va):
    # walk back to a push {.., lr}
    a=va&~1
    for k in range(0,0x4000,2):
        p=a-k; hw=struct.unpack_from('<H',T,p-BASE[0])[0]
        if (hw&0xff00)==0xb500: return p
        if hw==0xe92d: 
            hw2=struct.unpack_from('<H',T,p-BASE[0]+2)[0]
            if hw2&0x4000: return p
    return None
import json as _j
STUBS={int(k,16):v for k,v in _j.load(open(os.environ.get('STUBS','stubs.json'))).items()} if os.path.exists(os.environ.get('STUBS','stubs.json')) else {}
NIDNAMES={}
import glob,yaml
for f in glob.glob(os.environ.get('VITASDK','')+'/share/vita-headers/db/36*/*.yml'):
    try: y=yaml.safe_load(open(f))
    except Exception: continue
    for mod in (y.get('modules') or {}).values():
        for lib in (mod.get('libraries') or {}).values():
            for fn,nid in (lib.get('functions') or {}).items(): NIDNAMES[nid]=fn
def sname(t):
    if t in STUBS: l,n=STUBS[t]; return NIDNAMES.get(n,f'{l}:{n:08x}')
    return None
def dis2(va,n=40):
    i=va-BASE[0]
    for ins in md.disasm(T[i:i+n*4],va):
        extra=''
        if ins.mnemonic in('bl','blx','b.w','b') and ins.op_str.startswith('#'):
            t=int(ins.op_str[1:],16); s=sname(t)
            if s: extra='  ; '+s
        print(f'{ins.address:08x}: {ins.mnemonic:8} {ins.op_str}{extra}')
        n-=1
        if n<=0: break
