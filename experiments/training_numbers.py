import torch,math,random,itertools
torch.manual_seed(0)
# LR/Adam by hand trace on w*3=12
w=2.0;m=v=0
for t in range(1,4):
    g=2*(w*3-12)*3;m=.9*m+.1*g;v=.999*v+.001*g*g;mh=m/(1-.9**t);vh=v/(1-.999**t);s=.1*mh/(vh**.5+1e-8);print(t,'w%.3f g%.1f m%.2f v%.3f mh%.2f vh%.1f step%.3f'%(w,g,m,v,mh,vh,s));w-=s
# bf16 rounding
x=torch.tensor(1.,dtype=torch.bfloat16)
for u in(1e-4,1e-3,3e-3,5e-3):print(u,(x+torch.tensor(u,dtype=torch.bfloat16)).item())
a=torch.tensor(1.,dtype=torch.bfloat16);b=torch.tensor(1.)
for _ in range(1000):a=a+1e-4;b=b+1e-4
print('after 1000',a.item(),b.item())
# LoRA: fine-tune a net fully, SVD of delta
import torch.nn as nn,torch.nn.functional as F
d=128;n=6000
torch.manual_seed(0)
T=nn.Sequential(nn.Linear(d,256),nn.ReLU(),nn.Linear(256,10))
X=torch.randn(n,d);W0=torch.randn(d,10);
def lab(X,W):return (torch.tanh(X@W)+.3*(X[:,:10]*X[:,10:20])).argmax(1)
o=torch.optim.AdamW(T.parameters(),1e-3)
def fit(M,X,Y,o,st):
    for i in range(st):
        j=torch.randint(0,len(X),(256,));l=F.cross_entropy(M(X[j]),Y[j]);o.zero_grad();l.backward();o.step()
acc=lambda M,X,Y:(M(X).argmax(1)==Y).float().mean().item()
Xt=torch.randn(4000,d);fit(T,X,lab(X,W0),o,1500);print('base',acc(T,Xt,lab(Xt,W0)))
W1=W0.clone();W1[:,:3]=torch.randn(d,3);  # small task shift
import copy
Fm=copy.deepcopy(T);print('base on new',acc(T,Xt,lab(Xt,W1)));o=torch.optim.AdamW(Fm.parameters(),1e-3);fit(Fm,X,lab(X,W1),o,1500);print('full',acc(Fm,Xt,lab(Xt,W1)))
D=(Fm[0].weight-T[0].weight).detach();s=torch.linalg.svdvals(D);e=(s**2).cumsum(0)/(s**2).sum();print('energy rank',[(r,round(e[r-1].item(),2)) for r in(1,2,4,8,16,32,64)])
class L(nn.Module):
    def __init__(s,l,r):super().__init__();s.l=l;s.A=nn.Parameter(torch.randn(r,l.in_features)/r**.5*.1);s.B=nn.Parameter(torch.zeros(l.out_features,r));s.l.requires_grad_(False)
    def forward(s,x):return s.l(x)+(x@s.A.T)@s.B.T*2
for r in(1,2,4,8,16,32):
    torch.manual_seed(1);q=copy.deepcopy(T);q[0]=L(q[0],r);q[2]=L(q[2],r);p=[a for a in q.parameters() if a.requires_grad];fit(q,X,lab(X,W1),torch.optim.AdamW(p,3e-3),1500);print('rank',r,sum(a.numel() for a in p),round(acc(q,Xt,lab(Xt,W1)),3))
print('all params',sum(a.numel() for a in T.parameters()))
# DPO numbers
for m in(0,2,4,10,40):
    print('dpo margin',m,round(math.log(1+math.exp(-.1*m)),3),'grad weight',round(1/(1+math.exp(.1*m)),3))
# GRPO usefulness p(1-p); chance group of 8 gives signal
for p in(.01,.05,.1,.25,.5,.75,.95):print(p,round(1-p**8-(1-p)**8,2),round(p*(1-p),3))
# self consistency with distinct wrong answers: right p=.4, wrong spread over 5
random.seed(0)
for p,k in((.4,1),(.4,3),(.4,10),(.3,10)):
  for N in(5,15):
    c=0
    for _ in range(20000):
        a=[0 if random.random()<p else 1+random.randrange(k) for _ in range(N)];ct={x:a.count(x) for x in set(a)};mx=max(ct.values());b=[x for x in ct if ct[x]==mx];c+=random.choice(b)==0
    print(p,'wrong kinds',k,'vote',N,round(c/20000,2))
