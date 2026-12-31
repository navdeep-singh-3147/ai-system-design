import torch,torch.nn as nn,torch.nn.functional as F,math,random
torch.manual_seed(0)
# superposition: 20 features -> 5 dims, sparsity
n,d=20,5
for p in(1.,.3,.1,.03,.01):
    torch.manual_seed(0);W=nn.Parameter(torch.randn(d,n)*.1);b=nn.Parameter(torch.zeros(n));o=torch.optim.Adam([W,b],3e-3)
    imp=.95**torch.arange(n)
    for s in range(6000):
        x=torch.rand(1024,n)*(torch.rand(1024,n)<p);y=F.relu(x@W.T@W+b);l=(imp*(x-y)**2).sum(1).mean();o.zero_grad();l.backward();o.step()
    nm=W.norm(dim=0);print('active',p,'stored(norm>.7)',(nm>.7).sum().item(),'of 20')
# 1D diffusion / flow: data at -2 and +2 (half each). one-step regressor vs flow steps
def data(k):return (torch.randint(0,2,(k,1))*4-2.)+torch.randn(k,1)*.15
N=nn.Sequential(nn.Linear(1,64),nn.SiLU(),nn.Linear(64,1));o=torch.optim.Adam(N.parameters(),1e-3)
for s in range(3000):
    l=((N(torch.randn(512,1))-data(512))**2).mean();o.zero_grad();l.backward();o.step()
y=N(torch.randn(5000,1));print('one step direct: mean %.2f std %.2f'%(y.mean(),y.std()))
V=nn.Sequential(nn.Linear(2,128),nn.SiLU(),nn.Linear(128,128),nn.SiLU(),nn.Linear(128,1));o=torch.optim.Adam(V.parameters(),1e-3)
for s in range(8000):
    x0=torch.randn(1024,1);x1=data(1024);t=torch.rand(1024,1);l=((V(torch.cat([(1-t)*x0+t*x1,t],1))-(x1-x0))**2).mean();o.zero_grad();l.backward();o.step()
with torch.no_grad():
    for K in(1,2,4,8,20,50):
        x=torch.randn(20000,1)
        for k in range(K):x=x+V(torch.cat([x,torch.full_like(x,k/K)],1))/K
        good=((x.abs()-2).abs()<.5).float().mean().item();print('flow steps',K,'near a real value %.0f%%'%(100*good),'left/right %.2f'%((x<0).float().mean().item()))
    x=torch.tensor([[.3],[-.8]]);tr=[x.flatten().tolist()]
    for k in range(10):
        x=x+V(torch.cat([x,torch.full_like(x,k/10)],1))/10;tr.append([round(a,2) for a in x.flatten().tolist()])
    print(tr)
# fixed window vs bucket peak
random.seed(0);C=900;cap=600
fw=[0]*180;bk=[0]*180
# each customer wants 20 req/s constantly unlimited; limit 600/min
for t in range(180):fw[t]=0
for c in range(C):
    left=0
    for t in range(180):
        if t%60==0:left=600
        s=min(left,100);left-=s;fw[t]+=s
for c in range(C):
    b=100
    for t in range(180):
        b=min(100,b+10);s=min(b,100);b-=s;bk[t]+=s
print('fixed',max(fw),min(fw[60:]),'bucket after start',max(bk[5:]),bk[0])
# lock/visibility: job time lognormal, lock L: double start share
import statistics
js=[random.lognormvariate(math.log(40),.7) for _ in range(100000)]
q=sorted(js);print('p50 %.0f p95 %.0f p99 %.0f'%(q[50000],q[95000],q[99000]),{L:round(sum(j>L for j in js)/1000,2) for L in(60,120,200,300)})
