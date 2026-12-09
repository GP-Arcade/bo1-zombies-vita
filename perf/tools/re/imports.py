"""Writes stubs.json: import stub address -> (library, NID). Usage: EBOOT=eboot.bin python3 imports.py"""
import sys,struct,os
os.environ.setdefault('STUBS','/nonexistent')
from ebx import *
import make_bench_vpk as mb
d=open(EBOOT,'rb').read()
H,si,_=mb.unpack(d)
e_entry,=struct.unpack_from('<I',d,H['elf_offset']+0x18)
mi=e_entry&0x3fffffff; seg=e_entry>>30
m=SEG[seg][mi:mi+0x5c]
name=m[4:31].split(b'\0')[0]
imp_top,imp_end=struct.unpack_from('<II',m,0x30+0x8)  # guess layout
# module info: attr(2) ver(2) name[27] type(1) gp(4) exp_top exp_end imp_top imp_end
exp_top,exp_end,imp_top,imp_end=struct.unpack_from('<4I',m,0x24)
print(name,hex(exp_top),hex(exp_end),hex(imp_top),hex(imp_end))
S=SEG[0]; off=imp_top; stubs={}
while off<imp_end:
    sz=struct.unpack_from('<H',S,off)[0]
    if sz==0x34:
        ver,flags,nfunc,nvar,ntls=struct.unpack_from('<HHHHH',S,off+2)
        libnid,libname,_,fnid,fent,vnid,vent,tnid,tent=struct.unpack_from('<9I',S,off+0x10)
    else:  # 0x24
        ver,flags,nfunc,nvar,_=struct.unpack_from('<HHHHI',S,off+2)
        libnid,libname,fnid,fent,vnid,vent=struct.unpack_from('<6I',S,off+0xc)
    ln=cstr(libname)
    for k in range(nfunc):
        nid=struct.unpack_from('<I',rd(fnid+4*k,4))[0]; ent=struct.unpack_from('<I',rd(fent+4*k,4))[0]
        stubs[ent]=(ln,nid)
    off+=sz
import json
json.dump({hex(k):v for k,v in stubs.items()},open('stubs.json','w'))
print(len(stubs)); import collections; print(collections.Counter(l for l,_ in stubs.values()).most_common(40))
