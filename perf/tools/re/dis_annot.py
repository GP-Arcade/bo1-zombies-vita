"""Thumb disassembly with movw/movt targets resolved to strings. Usage: EBOOT=eboot.bin python3 dis_annot.py <hex va> <hex len>"""
import sys
from ebx import *
a=int(sys.argv[1],16); n=int(sys.argv[2],16)
i=a-BASE[0]
mw={}
for ins in md.disasm(T[i:i+n],a):
    o=ins.op_str.split(', ')
    note=''
    if ins.mnemonic=='movw' : mw[o[0]]=int(o[1][1:],0)
    if ins.mnemonic=='movt' and o[0] in mw:
        v=(int(o[1][1:],0)<<16)|mw[o[0]]
        s=None
        try: s=cstr(v)
        except Exception: pass
        note='; %x'%v + (' "%s"'%s[:90].replace('\n','\\n') if s and len(s)>2 and s.isprintable() else '')
    if ins.mnemonic in('bl','blx'):
        note='; call'
    print("  %x %-8s %s %s"%(ins.address,ins.mnemonic,ins.op_str,note))
