import faiss,numpy as np,time
rng=np.random.RandomState(0);d=64;n=100000
C=rng.randn(300,d)*1.0;X=(C[rng.randint(0,300,n)]+rng.randn(n,d)*.8).astype('float32');X/=np.linalg.norm(X,axis=1,keepdims=True)
Q=(C[rng.randint(0,300,500)]+rng.randn(500,d)*.8).astype('float32');Q/=np.linalg.norm(Q,axis=1,keepdims=True)
faiss.omp_set_num_threads(1)
ex=faiss.IndexFlatIP(d);ex.add(X);t=time.time();_,G=ex.search(Q,10);te=(time.time()-t)/500*1e3
rec=lambda I,G:np.mean([len(set(a)&set(b))/max(1,len(set(b)-{-1})) for a,b in zip(I,G)])
faiss.omp_set_num_threads(16);t=time.time();h=faiss.IndexHNSWFlat(d,16,faiss.METRIC_INNER_PRODUCT);h.hnsw.efConstruction=200;h.add(X);print('build',round(time.time()-t,1));faiss.omp_set_num_threads(1)
print('exact ms',round(te,2))
for ef in(10,20,50,100,200,400):
    h.hnsw.efSearch=ef;t=time.time();_,I=h.search(Q,10);dt=(time.time()-t)/500*1e3;print('ef',ef,'recall',round(rec(I,G),3),'ms',round(dt,3))
# int8
sq=faiss.IndexScalarQuantizer(d,faiss.ScalarQuantizer.QT_8bit,faiss.METRIC_INNER_PRODUCT);sq.train(X);sq.add(X);_,I=sq.search(Q,10);print('int8 recall',round(rec(I,G),3))
B=(X>0);pb=np.packbits(B,1);qb=np.packbits(Q>0,1);b=faiss.IndexBinaryFlat(d);b.add(pb)
for k in(10,100,400):
    _,I=b.search(qb,k);
    if k>10:I=np.array([i[np.argsort(-(X[i]@q))[:10]] for i,q in zip(I,Q)])
    print('binary',k,'recall',round(rec(I,G),3))
# filter
for s in(.2,.02,.005,.001):
    al=np.sort(rng.choice(n,int(n*s),replace=False));sub=faiss.IndexFlatIP(d);sub.add(X[al]);t=time.time();_,g=sub.search(Q,10);tx=(time.time()-t)/500*1e3;g=al[g]
    h.hnsw.efSearch=100;_,I=h.search(Q,100);S=set(al.tolist());post=[[i for i in r if i in S][:10] for r in I];pr=np.mean([len(set(a)&set(b))/10 for a,b in zip(post,g)]);em=np.mean([len(p)==0 for p in post])
    p=faiss.SearchParametersHNSW(sel=faiss.IDSelectorBatch(al),efSearch=100);t=time.time();_,I=h.search(Q,10,params=p);ti=(time.time()-t)/500*1e3
    print('allowed',s,'post-filter recall %.2f empty %.2f | inside recall %.2f ms %.2f | exact on allowed ms %.3f'%(pr,em,rec(I,g),ti,tx))
