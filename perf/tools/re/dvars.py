"""Lists bo1_/r_vita_/cg_mod_ dvars with their type and (heuristic) description. Usage: EBOOT=eboot.bin python3 dvars.py"""
from ebx import *
import re,bisect
REG={0x812db408:'bool',0x812db448:'?448',0x812db488:'int',0x812db4c4:'float'}
relocs_by_loc=sorted((l,t) for l,t,c in R if c==47)
locs=[l for l,_ in relocs_by_loc]
names={}
for m in re.finditer(rb'\0((?:bo1_|r_vita_|cg_mod_)[A-Za-z0-9_]*)\0',T):
    names[BASE[0]+m.start(1)]=m.group(1).decode()
rows=[]
for va,n in names.items():
    for loc,c in X[va]:
        if c!=47: continue
        i=loc-BASE[0]; kind=None; end=loc+160; imms=[]
        for ins in md.disasm(T[i:i+160],loc):
            if ins.mnemonic=='bl':
                t=int(ins.op_str[1:],16); kind=REG.get(t); end=ins.address; break
        if not kind: continue
        # start a bit before too
        a=bisect.bisect_left(locs,loc-40); b=bisect.bisect_left(locs,end)
        descs=[cstr(t) for l,t in relocs_by_loc[a:b] if t!=va and 0x81800000<t<0x81a00000]
        descs=[d for d in descs if d and len(d)>12 and ' ' in d]
        rows.append((n,kind,descs[0] if descs else ''))
for r in sorted(set(rows)): print(f'{r[0]:34} {r[1]:6} {r[2][:230]}')
