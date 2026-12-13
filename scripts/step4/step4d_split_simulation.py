# MOZHI Step 4d - READ-ONLY split-strategy SIMULATION. Writes only a statistics CSV; no split files are created.
# Usage: python scripts/step4/step4d_split_simulation.py <training_ready.csv> <out_stats.csv>
# Read-only, in-memory simulation; writes only a small stats CSV to the path given.
import csv, sys, hashlib, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.stdout.reconfigure(encoding='utf-8'); csv.field_size_limit(2**31-1)
TR, OUTCSV = sys.argv[1], sys.argv[2]
SUBS=["isolated_errors","rwe_nwe","rwe_se","se_nwe","se_rwe_nwe"]
h=lambda s:int.from_bytes(hashlib.blake2b(s.encode(),digest_size=8).digest(),'little')
L=lambda s:s.replace('\u200b','').replace(' ','')
hi,hc,F=[],[],[]
with open(TR,encoding='utf-8',newline='') as f:
    r=csv.reader(f); next(r)
    for row in r:
        hi.append(h(L(row[2]))); hc.append(h(L(row[3])))
        F.append([int(x) for x in row[6:14]]+[1 if row[1]==s else 0 for s in SUBS])
N=len(hi); hi=np.array(hi,dtype=np.uint64); hc=np.array(hc,dtype=np.uint64); F=np.array(F,dtype=np.int64)
nodes,inv=np.unique(np.concatenate([hi,hc]),return_inverse=True)
g=coo_matrix((np.ones(N,dtype=np.int8),(inv[:N],inv[N:])),shape=(len(nodes),)*2).tocsr()
_,lab=connected_components(g,directed=False); comp=lab[inv[:N]]; _,comp=np.unique(comp,return_inverse=True)
C=comp.max()+1; size=np.bincount(comp,minlength=C)
CF=np.zeros((C,F.shape[1]+1),dtype=np.float64); np.add.at(CF[:,:-1],comp,F); CF[:,-1]=size
tot=CF.sum(0); tgt=np.array([.8,.1,.1])
rng=np.random.default_rng(42)
def costf(acc): return (((acc-tgt[:,None]*tot)/(tgt[:,None]*tot))**2).sum()
# random initial assignment by row-quota
order=rng.permutation(C); assign=np.empty(C,dtype=int); acc=np.zeros((3,CF.shape[1])); filled=np.zeros(3)
for c in order:
    k=int(np.argmax(tgt*N-filled)); assign[c]=k; acc[k]+=CF[c]; filled[k]+=size[c]
cur=costf(acc); print('initial cost',round(cur,4))
for it in range(300000):
    c=int(rng.integers(C)); a=assign[c]
    if rng.random()<0.5:
        b=int(rng.integers(3))
        if b==a: continue
        acc[a]-=CF[c]; acc[b]+=CF[c]; nc=costf(acc)
        if nc<cur: cur=nc; assign[c]=b
        else: acc[b]-=CF[c]; acc[a]+=CF[c]
    else:
        d=int(rng.integers(C)); b=assign[d]
        if b==a: continue
        delta=CF[c]-CF[d]; acc[a]-=delta; acc[b]+=delta; nc=costf(acc)
        if nc<cur: cur=nc; assign[c]=b; assign[d]=a
        else: acc[a]+=delta; acc[b]-=delta
print('final cost',round(cur,6))
names=["RWE_M","RWE_KN","SE_VA","SE_VD","NWE_INS","NWE_SUB","NWE_DEL","NWE_TPN"]+["subset:"+s for s in SUBS]
rows=[]
for j,n in enumerate(names):
    whole=tot[j]/N; v=[acc[k,j]/acc[k,-1] for k in range(3)]
    rows.append([n,f"{100*whole:.2f}"]+[f"{100*x:.2f}" for x in v]+[f"{100*(x-whole)/whole:+.1f}" for x in v])
rows.append(["rows",N]+[int(acc[k,-1]) for k in range(3)]+[f"{100*acc[k,-1]/N:.2f}%" for k in range(3)])
rows.append(["components",C]+[int((assign==k).sum()) for k in range(3)]+["","",""])
with open(OUTCSV,'w',encoding='utf-8',newline='') as f:
    w=csv.writer(f,lineterminator='\n'); w.writerow(["metric","whole_pct","train_pct","validation_pct","test_pct","train_reldiff_pct","val_reldiff_pct","test_reldiff_pct"]); w.writerows(rows)
for r in rows: print(r)
# leakage check by construction
for k1 in range(3):
    for k2 in range(k1+1,3):
        a=set(np.unique(np.concatenate([hi[assign[comp]==k1],hc[assign[comp]==k1]]))); b=np.unique(np.concatenate([hi[assign[comp]==k2],hc[assign[comp]==k2]]))
        print('shared texts', k1, k2, sum(1 for x in b if x in a))
