import torch,torch.nn as nn,torch.nn.functional as F,math
torch.set_num_threads(8)
# world: text = topic(50) + detail(20 per topic) ; question noisy view. details within topic are similar
T,D,d=50,20,64
def run(mode,bs,seed=0,steps=600):
    torch.manual_seed(7);tp=torch.randn(T,d);dt=torch.randn(T,D,d)*.35;docs=(tp[:,None]+dt).reshape(-1,d);R=torch.linalg.qr(torch.randn(d,d))[0]
    noise=torch.randn(d,d)
    q=lambda i:(docs[i]@R)+.35*torch.randn(len(i),d)
    torch.manual_seed(seed);Q=nn.Sequential(nn.Linear(d,128),nn.GELU(),nn.Linear(128,48));P=nn.Sequential(nn.Linear(d,128),nn.GELU(),nn.Linear(128,48));o=torch.optim.AdamW([*Q.parameters(),*P.parameters()],2e-3)
    N=T*D
    for s in range(steps):
        i=torch.randperm(N)[:bs];a=F.normalize(Q(q(i)),dim=-1)
        c=docs[i]
        if mode=='hard': # 4 negatives same topic
            h=(i//D)[:,None]*D+torch.randint(0,D,(bs,4));bad=h==i[:,None];h=torch.where(bad,(h//D)*D+(h+1)%D,h);c=torch.cat([c,docs[h.flatten()]])
        S=a@F.normalize(P(c),dim=-1).T/.05
        same=torch.cat([i,h.flatten()])[None]==i[:,None] if mode=='hard' else i[None]==i[:,None]
        same[torch.arange(bs),torch.arange(bs)]=False;S=S.masked_fill(same,-1e9)
        l=F.cross_entropy(S,torch.arange(bs));o.zero_grad();l.backward();o.step()
    with torch.no_grad():
        i=torch.arange(N).repeat(3);a=F.normalize(Q(q(i)),dim=-1);S=a@F.normalize(P(docs),dim=-1).T;top=S.topk(5).indices
        return round((top[:,0]==i).float().mean().item(),2),round((top==i[:,None]).any(1).float().mean().item(),2),round((top[:,0]//D==i//D).float().mean().item(),2),round(l.item(),3)
for m,b in(('rand',8),('rand',32),('rand',128),('rand',512),('hard',8),('hard',32)):print(m,b,run(m,b))
