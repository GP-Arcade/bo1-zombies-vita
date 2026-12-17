"""Registration facts of named dvars: type, default (bool regs 0x812db408 = false, 0x812db448 = true), global and
reader functions (heuristic). Usage: EBOOT=eboot.bin python3 dvarinfo.py r_vita_lmbake ..."""
import sys, bisect
from ebx import *
REG={0x812db408:('bool',0),0x812db448:('bool',1),0x812db488:('int',None),0x812db4c4:('float?',None)}
def regs_before(addr, n=40):
    """crude: track movs/movw/mov immediate into r1-r3 within n bytes before"""
    i=addr-BASE[0]; vals={}
    for ins in md.disasm(T[i-n:i+4],addr-n):
        if ins.address>=addr: break
        ops=ins.op_str.split(', ')
        if ins.mnemonic in('movs','mov','movw','mov.w') and len(ops)==2 and ops[1].startswith('#'):
            vals[ops[0]]=int(ops[1][1:],0)
        elif ins.mnemonic in('movs','mov') and len(ops)==2 and ops[0] in vals:
            vals[ops[0]]=ops[1]
    return vals
def func_start(a):
    # scan back for push
    i=a-BASE[0]
    for back in range(0,0x4000,2):
        j=i-back
        hw=struct.unpack_from('<H',T,j)[0]
        if (hw&0xff00)==0xb500 or hw==0xe92d:
            return BASE[0]+j
    return None
for name in sys.argv[1:]:
    for va in find_str(name):
        for loc,c in X[va]:
            if c!=47: continue
            i=loc-BASE[0]; call=None; glob=None
            ins_list=list(md.disasm(T[i:i+80],loc))
            for k,ins in enumerate(ins_list):
                if ins.mnemonic=='bl' and call is None:
                    call=int(ins.op_str[1:],16); callat=ins.address
                    # after call: movw/movt r3 then str r0,[r3]
                    lo=hi=None
                    for ins2 in ins_list[k+1:k+8]:
                        o=ins2.op_str.split(', ')
                        if ins2.mnemonic=='movw' and o[0]=='r3': lo=int(o[1][1:],0)
                        if ins2.mnemonic=='movt' and o[0]=='r3': hi=int(o[1][1:],0)
                        if ins2.mnemonic=='str' and o[0]=='r0' and lo is not None and hi is not None:
                            glob=(hi<<16)|lo; break
                    break
            if call is None: continue
            kind=REG.get(call,('fn_%x'%call,None))
            rv=regs_before(callat)
            print("%-24s reg@%x %s default=%s r1..r3=%s glob=%s"%(name,callat,kind[0],kind[1] if kind[1] is not None else rv.get('r1'),
                  {k:v for k,v in rv.items() if k in('r1','r2','r3','r5')}, hex(glob) if glob else None))
            if glob:
                users=sorted(set(func_start(l) for l,cc in X[glob] if cc in(47,48)))
                print("    readers(fn starts):", ' '.join(hex(u) for u in users if u))
