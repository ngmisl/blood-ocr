#!/usr/bin/env python3
"""Trains the digit reader on lines drawn by `lines.py`.

    python3 tools/digits/train.py OUT.npz STEPS RATE VAL.npz TRAIN.npz... [--from STATE.pickle]

The network sees a line 32 points high and says for every second column which sign stands there (CTC). While it
learns, each layer is normalised; `fold` puts that into the weights, so that reading needs nothing of it.
`tools/pack_digits.py OUT.npz` packs the result into `ocr/model_digits.blood`. Needs jax and optax.
"""
import pickle, sys, time
import jax, jax.numpy as jnp, numpy as np, optax

def conv(x,w,b,pad,dil=1): return jax.lax.conv_general_dilated(x,w,(1,1),pad,rhs_dilation=(1,dil),dimension_numbers=("NHWC","HWIO","NHWC"))+b
def pool(x,h,w): return jax.lax.reduce_window(x,-jnp.inf,jax.lax.max,(1,h,w,1),(1,h,w,1),"VALID")
S1=((1,1),(1,1))
def load(files,cap=(72,144,280)):
    B={c:([],[],[]) for c in cap}
    for f in files:
        z=np.load(f); at=np.concatenate([[0],np.cumsum(z["w"])*32]); la=np.concatenate([[0],np.cumsum(z["n"])]); px,lab=z["px"],z["lab"]
        for i in range(len(z["w"])):
            w=int(z["w"][i]); l=lab[la[i]:la[i+1]]; c=next(c for c in cap if w<=c and len(l)<=c//4)
            a=np.zeros((32,c),np.uint8); a[:,:w]=px[at[i]:at[i+1]].reshape(w,32).T; q=np.zeros(c//4,np.uint8); q[:len(l)]=l; B[c][0].append(a); B[c][1].append(q); B[c][2].append(((w+1)//2,len(l)))
    return {c:tuple(np.array(x) for x in v) for c,v in B.items() if v[0]}
def greedy(lo,t):
    k=lo[:t].argmax(-1); out=[]; q=0
    for x in k:
        if x!=q and x: out.append(int(x))
        q=x
    return out

CH=(12,24,48,64); K=36
SH=[(3,3,1,CH[0]),(3,3,CH[0],CH[1]),(3,3,CH[1],CH[2]),(4,3,CH[2],CH[3]),(1,5,CH[3],CH[3]),(1,5,CH[3],CH[3]),(1,1,CH[3],K)]
def init(key):
    ks=jax.random.split(key,7); p={"w":[jax.random.normal(k,s)*np.sqrt(2/(s[0]*s[1]*s[2])) for k,s in zip(ks,SH)],"g":[jnp.ones(s[3])*(.3 if i in(4,5) else 1.) for i,s in enumerate(SH[:6])],"b":[jnp.zeros(s[3]) for s in SH]}
    st=[(jnp.zeros(s[3]),jnp.ones(s[3])) for s in SH[:6]]; return p,st
def net2(p,st,x,m,train):   # m: N,W mask of real columns at half width
    new=[]; r=jax.nn.relu
    def bn(i,y,mask):
        if train:
            w=mask[:,None,:,None]; n=w.sum()*y.shape[1]; mu=(y*w).sum((0,1,2))/n; v=(((y-mu)**2)*w).sum((0,1,2))/n; new.append((st[i][0]*.99+mu*.01,st[i][1]*.99+v*.01))
        else: mu,v=st[i]; new.append(st[i])
        return (y-mu)/jnp.sqrt(v+1e-4)*p["g"][i]+p["b"][i]
    c=lambda i,x,pad,d=1: conv(x,p["w"][i],0.,pad,d); full=jnp.repeat(m,2,1)
    x=pool(r(bn(0,c(0,x,S1),full)),2,2); x=pool(r(bn(1,c(1,x,S1),m)),2,1); x=pool(r(bn(2,c(2,x,S1),m)),2,1)
    x=r(bn(3,c(3,x,((0,0),(1,1))),m)); x=x+r(bn(4,c(4,x,((0,0),(4,4)),2),m)); x=x+r(bn(5,c(5,x,((0,0),(8,8)),4),m))
    return (c(6,x,((0,0),(0,0)))+p["b"][6])[:,0],new
def fold(p,st):
    out=[]
    for i in range(6):
        mu,v=map(np.asarray,st[i]); s=np.asarray(p["g"][i])/np.sqrt(v+1e-4); out.append((np.asarray(p["w"][i])*s,np.asarray(p["b"][i])-mu*s))
    out.append((np.asarray(p["w"][6]),np.asarray(p["b"][6]))); return out

def save(out,layers): np.savez(out,**{f"w{i}":np.asarray(w,np.float32) for i,(w,b) in enumerate(layers)},**{f"b{i}":np.asarray(b,np.float32) for i,(w,b) in enumerate(layers)})

ARGS=sys.argv[1:]; START=None
if "--from" in ARGS: k=ARGS.index("--from"); START=ARGS[k+1]; del ARGS[k:k+2]
OUT,STEPS,LR=ARGS[0],int(ARGS[1]),float(ARGS[2])
T=load(ARGS[4:]); V=load([ARGS[3]]); print({k:len(v[0]) for k,v in T.items()},flush=True)
p,st=pickle.load(open(START,"rb")) if START else init(jax.random.PRNGKey(3)); p,st=jax.tree.map(jnp.asarray,(p,st))
opt=optax.chain(optax.clip_by_global_norm(5.0),optax.adamw(optax.warmup_cosine_decay_schedule(LR/10,LR,150,STEPS,LR/100),weight_decay=1e-3))
def loss(p,st,x,l,n):
    t=jnp.arange(x.shape[2]//2)[None]<n[:,:1]; lo,new=net2(p,st,x[...,None].astype(jnp.float32)/255,t.astype(jnp.float32),True); m=jnp.arange(l.shape[1])[None]>=n[:,1:]
    return optax.ctc_loss(lo,1-t.astype(jnp.float32),l.astype(jnp.int32),m.astype(jnp.float32),log_epsilon=-1e5).mean(),new
@jax.jit
def step(p,st,s,e,x,l,n):
    (v,st),g=jax.value_and_grad(loss,has_aux=True)(p,st,x,l,n); u,s=opt.update(g,s,p); p=optax.apply_updates(p,u); return p,st,s,jax.tree.map(lambda a,b:a*.997+b*.003,e,(p,st)),v
f=jax.jit(lambda p,st,x:net2(p,st,x,jnp.ones((x.shape[0],x.shape[2]//2)),False)[0])
def test(p,st,D,m=1500):
    ok=n=0
    for c,(x,l,z) in D.items():
        x,l,z=x[:m],l[:m],z[:m]; lo=np.asarray(f(p,st,jnp.asarray(x[...,None],jnp.float32)/255))
        for i in range(len(x)): ok+=greedy(lo[i],z[i,0])==list(l[i,:z[i,1]]); n+=1
    return ok/n
s=opt.init(p); e=(p,st); r=np.random.default_rng(int(time.time())); size={72:128,144:96,280:64}; cs=list(T); w=np.array([len(T[c][0]) for c in cs])/1.0; w/=w.sum(); t0=time.time(); av=None
for i in range(STEPS):
    c=cs[r.choice(len(cs),p=w)]; x,l,n=T[c]; j=np.sort(r.integers(0,len(x),size[c]))
    p,st,s,e,v=step(p,st,s,e,jnp.asarray(x[j]),jnp.asarray(l[j]),jnp.asarray(n[j])); v=float(v); av=v if av is None else av*.99+v*.01
    if (i+1)%250==0:
        q=jax.tree.map(np.asarray,e); pickle.dump(q,open(OUT+".pickle","wb")); save(OUT,fold(*q)); print(i+1,"loss %.3f"%av,"unseen fonts, whole line right %.3f"%(test(*e,V,500) if i>1200 else test(p,st,V,500)),"%.0f s"%(time.time()-t0),flush=True)
print("end: %.4f"%test(*e,V))
