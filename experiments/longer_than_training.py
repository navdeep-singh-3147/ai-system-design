# tiny char-model: induction / positions extrapolation: copy task "find the token after the marker"
import torch,math,torch.nn as nn,torch.nn.functional as F,time
torch.set_num_threads(8)
V=32
def rope(x,pos,base=1e4):
    d=x.shape[-1];inv=1/base**(torch.arange(0,d,2)/d);a=pos[:,None]*inv
    x1,x2=x[...,::2],x[...,1::2];c,s=a.cos(),a.sin()
    return torch.stack((x1*c-x2*s,x1*s+x2*c),-1).flatten(-2)
class B(nn.Module):
    def __init__(s,d,h,mode):
        super().__init__();s.h=h;s.mode=mode;s.n1=nn.LayerNorm(d);s.n2=nn.LayerNorm(d);s.q=nn.Linear(d,3*d);s.o=nn.Linear(d,d);s.f=nn.Sequential(nn.Linear(d,4*d),nn.GELU(),nn.Linear(4*d,d))
    def forward(s,x,pos):
        b,n,d=x.shape;q,k,v=s.q(s.n1(x)).view(b,n,3,s.h,d//s.h).permute(2,0,3,1,4)
        if s.mode=='rope':q,k=rope(q,pos),rope(k,pos)
        x=x+s.o(F.scaled_dot_product_attention(q,k,v,is_causal=True).transpose(1,2).reshape(b,n,d));return x+s.f(s.n2(x))
class M(nn.Module):
    def __init__(s,mode,d=96,h=4,L=3):
        super().__init__();s.mode=mode;s.e=nn.Embedding(V,d);s.p=nn.Embedding(1024,d);s.b=nn.ModuleList([B(d,h,mode) for _ in range(L)]);s.n=nn.LayerNorm(d);s.u=nn.Linear(d,V)
    def forward(s,x,scale=1.):
        pos=torch.arange(x.shape[1])*1.0*scale;h=s.e(x)
        if s.mode=='table':h=h+s.p(torch.arange(x.shape[1]))
        for b in s.b:h=b(h,pos)
        return s.u(s.n(h))
def batch(n,bs=64):  # repeated random sequence: second half predictable by induction
    h=torch.randint(0,V,(bs,n//2));return torch.cat((h,h),1)
def ev(m,n,scale=1.):
    with torch.no_grad():
        x=batch(n,32);p=m(x[:,:-1],scale).argmax(-1);k=n//2;return (p[:,k:]==x[:,k+1:]).float().mean().item()

torch.manual_seed(1);m=M('rope');o=torch.optim.AdamW(m.parameters(),2e-3)
def tr(steps,lo,hi,scale,lr=None):
    if lr:
        for g in o.param_groups:g['lr']=lr
    for i in range(steps):
        n=int(torch.randint(lo,hi+1,(1,)))//2*2;x=batch(n,64 if hi<=64 else 24);l=F.cross_entropy(m(x[:,:-1],scale)[:,n//2:].flatten(0,1),x[:,n//2+1:].flatten());o.zero_grad();l.backward();nn.utils.clip_grad_norm_(m.parameters(),1.);o.step()
tr(1000,16,64,1.);print('trained to 64',{n:round(ev(m,n),2) for n in(32,64,96,128,256)})
print('slower clocks x0.25',{n:round(ev(m,n,.25),2) for n in(32,64,96,128,256)})
import copy;sd=copy.deepcopy(m.state_dict())
for sc in(1.,.25):
  m.load_state_dict(sd);o=torch.optim.AdamW(m.parameters(),1e-3)
  for k in range(3):tr(60,16,256,sc);print('scale',sc,'after',60*(k+1),{n:round(ev(m,n,sc),2) for n in(32,64,128,256)},flush=True)
