import pickle, struct, sys, time, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.probe import Proc
res=pickle.load(open('tools/work/mod_candidates.pkl','rb'))
addrs=[r[0] for r in res]
p=Proc(); t0=time.time(); last={}; end=t0+120
print('polling',len(addrs),'candidates pid',p.pid,flush=True)
while time.time()<end:
    for a in addrs:
        b=p.read(a,4)
        if not b or len(b)<4: continue
        v=struct.unpack('<I',b)[0]
        if a in last and last[a]!=v:
            print(f'{time.time()-t0:6.2f} {hex(a)} {last[a]:x}->{v:x}',flush=True)
        last[a]=v
    time.sleep(0.15)
print('done',flush=True)
