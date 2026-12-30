import numpy as np,sys
for n in ('vkl','hlop','posle'):
    d=np.load(f'dv5/{n}.npz'); t=list(d['t']); tr=list(d['tr']); R=d['ruki']; K=d['kam'][:,:3]; o=[]
    for i,x in enumerate(t):
        if x in tr:
            r=R[tr.index(x)]
            for a,z in ((0,'L'),(3,'R')):
                p=r[a:a+3]; P=np.concatenate([np.linspace(p[0],p[1],20),np.linspace(p[1],p[1]+(p[2]-p[1])*2.1,20)]); o.append((np.linalg.norm(P-K[i],axis=1).min(),x,z))
    o.sort(); seen=[]; 
    for m in o:
        if all(abs(m[1]-q[1])>8 or m[2]!=q[2] for q in seen): seen.append(m)
        if len(seen)>7: break
    print(n,[(round(float(a)*100,1),int(b),c) for a,b,c in seen],'z мин',K[:,2].min().round(2))
