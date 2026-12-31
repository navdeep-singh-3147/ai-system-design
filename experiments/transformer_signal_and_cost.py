import torch,math,time,torch.nn as nn,torch.nn.functional as F
torch.manual_seed(0)
# 1 residual vs none, depth 30: gradient at first layer
def net(depth,res,norm,d=64):
    L=nn.ModuleList([nn.Sequential(nn.Linear(d,4*d),nn.GELU(),nn.Linear(4*d,d)) for _ in range(depth)]);N=nn.ModuleList([nn.LayerNorm(d) if norm else nn.Identity() for _ in range(depth)])
    def f(x):
        for l,n in zip(L,N): x=x+l(n(x)) if res else l(n(x))
        return x
    return L,f
for depth in(4,12,30):
    for res,norm in((0,0),(1,0),(1,1)):
        torch.manual_seed(0);L,f=net(depth,res,norm);x=torch.randn(64,64);y=f(x);(y**2).mean().backward()
        g=[l[0].weight.grad.norm().item() for l in L];print('depth',depth,'res',res,'norm',norm,'first %.2e last %.2e out %.2e'%(g[0],g[-1],y.std().item()))
# 2 attention vs ffn cost crossover
d=4096;ff=14336
for n in(1000,4000,16000,64000,128000):
    att=2*n*n*2*d/2*1  # QK^T + weights*V, causal half: 2*n^2*d mults/adds
    proj=2*n*(d*d+2*d*(d//4)+d*d)
    ffn=2*n*3*d*ff
    print(n,'pair %.2e proj %.2e ffn %.2e share pair %.2f'%(att,proj,ffn,att/(att+proj+ffn)))
# 3 rope: similarity of position p with 0 per clock
base=1e4;dim=128
inv=1/base**(torch.arange(0,dim,2)/dim);print('periods',[round(2*math.pi/inv[i].item()) for i in(0,8,16,32,48,63)])
def sim(delta):return torch.cos(delta*inv).mean().item()
print([(k,round(sim(k),3)) for k in(0,1,2,5,20,100,1000,8000,32000)])
# 4 lora svd: delta W of a fine-tune on small net
