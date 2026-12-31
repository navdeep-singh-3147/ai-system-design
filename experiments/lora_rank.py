import torch,math,copy,torch.nn as nn,torch.nn.functional as F
d=128;n=20000
torch.manual_seed(0)
T=nn.Sequential(nn.Linear(d,256),nn.ReLU(),nn.Linear(256,10))
X=torch.randn(n,d);W0=torch.randn(d,10);
def lab(X,W):return (X@W).argmax(1)
o=torch.optim.AdamW(T.parameters(),1e-3)
def fit(M,X,Y,o,st):
    for i in range(st):
        j=torch.randint(0,len(X),(256,));l=F.cross_entropy(M(X[j]),Y[j]);o.zero_grad();l.backward();o.step()
acc=lambda M,X,Y:(M(X).argmax(1)==Y).float().mean().item()
Xt=torch.randn(4000,d);fit(T,X,lab(X,W0),o,1500);print('base',acc(T,Xt,lab(Xt,W0)))
W1=W0+torch.randn(d,2)@torch.randn(2,10)*.8;  # small task shift
import copy
Fm=copy.deepcopy(T);print('base on new',acc(T,Xt,lab(Xt,W1)));o=torch.optim.AdamW(Fm.parameters(),1e-3);fit(Fm,X,lab(X,W1),o,1500);print('full',acc(Fm,Xt,lab(Xt,W1)))
D=(Fm[0].weight-T[0].weight).detach();s=torch.linalg.svdvals(D);e=(s**2).cumsum(0)/(s**2).sum();print('energy rank',[(r,round(e[r-1].item(),2)) for r in(1,2,4,8,16,32,64)])
class L(nn.Module):
    def __init__(s,l,r):super().__init__();s.l=l;s.A=nn.Parameter(torch.randn(r,l.in_features)/r**.5*.1);s.B=nn.Parameter(torch.zeros(l.out_features,r));s.l.requires_grad_(False)
    def forward(s,x):return s.l(x)+(x@s.A.T)@s.B.T*2
for r in(1,2,4,8,16,32):
    torch.manual_seed(1);q=copy.deepcopy(T);q[0]=L(q[0],r);q[2]=L(q[2],r);p=[a for a in q.parameters() if a.requires_grad];fit(q,X,lab(X,W1),torch.optim.AdamW(p,3e-3),1500);print('rank',r,sum(a.numel() for a in p),round(acc(q,Xt,lab(Xt,W1)),3))
