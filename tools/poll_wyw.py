import struct, sys, time, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.probe import Proc
BASE=0x140000000; ROOT=0x2C553A8
p=Proc(); t0=time.time(); last=None; end=t0+90
print('polling pid',p.pid,flush=True)
while time.time()<end:
    try:
        v=struct.unpack('<Q',p.read(BASE+ROOT,8))[0]
        if v:
            v=struct.unpack('<Q',p.read(v+0x70,8))[0]
        if v:
            v=struct.unpack('<Q',p.read(v+0x28,8))[0]
        if not v:
            cur=('null',)
        else:
            b=p.read(v,0x48)
            cur=(hex(v),hex(struct.unpack_from('<Q',b,0)[0]),b[0x40],b[0x41],
                 tuple(round(x,2) for x in struct.unpack_from('<4f',b,0x30)))
    except Exception as e:
        cur=('err',str(e))
    if cur!=last:
        print(f'{time.time()-t0:6.2f} {cur}',flush=True); last=cur
    time.sleep(0.2)
print('done',flush=True)
