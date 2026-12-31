import torch as t
from torch.nn import functional as F
from calibrate import *
t.manual_seed(130)
t.set_float32_matmul_precision('high')
print(t.cuda.get_device_name(),t.__version__)
names=json.loads(Path('inputs/names.json').read_text())
def train(n,w,bits):
    W=t.tensor(w.copy(),device='cuda').flatten(1)
    groups=64 if W.size(1)%64==0 else 32
    assert W.size(1)%groups==0
    qmax=2**(bits-1)-1
    V=W.view(-1,groups)
    scale=V.abs().amax(1,keepdim=True)/qmax
    def quant(s):return (V/s).round().clamp(-qmax-1,qmax)
    besterr=t.full_like(scale,1e9)
    for f in [.72,.78,.84,.9,.94,.98,1.,1.02,1.05]:
        s=scale*f
        err=(quant(s)*s-V).square().sum(1,keepdim=True)
        if f==.72:best=s
        best=t.where(err<besterr,s,best)
        besterr=t.minimum(besterr,err)
    scale=best.half().float()
    q0=quant(scale)
    def export(q,s):
        return q.view(W.shape).cpu().numpy().astype('i1'),s.flatten().half().cpu().numpy()
    initial=export(q0,scale)
    if n.input[0] not in names:return initial,initial,0.,0.
    X=t.tensor(np.load(f'inputs/{names.index(n.input[0])}.npy'),device='cuda',dtype=t.float32)
    attr={a.name:H.get_attribute_value(a) for a in n.attribute}
    p=attr['pads'][0]
    dil=attr.get('dilations',[1])[0]
    X=F.pad(X,(p,p)).unfold(1,2*p+1,1)[:,:,::dil].permute(0,2,1).reshape(W.shape[1],-1)
    H0=(X@X.T)/X.size(1)
    H0/=H0.diag().mean()
    H0+=.022*t.eye(len(H0),device='cuda')
    val=V/scale
    lower=val.floor().clamp(-qmax-1,qmax-1)
    delta=(val-lower).clamp(0,1)
    logits=t.logit((delta+.1)/1.2).requires_grad_()
    gain=t.zeros_like(scale,requires_grad=True)
    opt=t.optim.Adam([dict(params=[logits],lr=.095),dict(params=[gain],lr=.003)],fused=True)
    def loss(q,s):
        diff=(q*s-V).view_as(W)
        return (diff*(diff@H0)).sum()/V.square().sum()
    start=float(loss(q0,scale))
    minimum=start
    chosen=initial
    for i in range(121):
        frac=(1.2*logits.sigmoid()-.1).clamp(0,1)
        s=scale*(1+gain.clamp(-.15,.15))
        if i%20==0:
            with t.no_grad():
                q=lower+frac.round()
                err=float(loss(q,s.half().float()))
                if err<minimum:
                    minimum=err
                    chosen=export(q,s)
        if i==120:break
        soft=loss(lower+frac,s)
        reg=(frac*(1-frac)).mean()*start*min(4,max(0,(i-15)/20))
        opt.zero_grad(set_to_none=True)
        (soft+reg).backward()
        opt.step()
    return initial,chosen,start,minimum
out={};base={}
start=time.time()
for i,(n,w,bits) in enumerate(layers()):
    a,b,e,f=train(n,w,bits)
    for dest,z in [(out,b),(base,a)]:
        dest[f'q{i}'],dest[f's{i}']=z
    print(i,n.name,bits,round(e,7),round(f,7),round(time.time()-start,1),flush=True)
np.savez('trained.npz',**out)
np.savez('rounded.npz',**base)
print('MiB',t.cuda.max_memory_allocated()//2**20)

