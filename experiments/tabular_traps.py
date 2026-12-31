import numpy as np,warnings;warnings.filterwarnings('ignore')
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier,HistGradientBoostingClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import *
rng=np.random.RandomState(0)
X,y=make_classification(30000,20,n_informative=8,n_redundant=2,weights=[.985],class_sep=.9,flip_y=.005,random_state=1)
print('fraud share',y.mean())
Xa,Xt,ya,yt=train_test_split(X,y,test_size=.3,stratify=y,random_state=0)
def over(X,y,k):
    i=np.where(y==1)[0];j=np.repeat(i,k);return np.vstack([X,X[j]]),np.r_[y,y[j]]
def rep(n,m,Xt=Xt,yt=yt):
    p=m.predict_proba(Xt)[:,1];print(n,'AUC %.3f PRAUC %.3f prec %.2f rec %.2f meanp %.3f brier %.4f'%(roc_auc_score(yt,p),average_precision_score(yt,p),precision_score(yt,p>.5),recall_score(yt,p>.5),p.mean(),brier_score_loss(yt,p)))
for n,m in(('tree',DecisionTreeClassifier(random_state=0)),('logreg',LogisticRegression(max_iter=1000)),('forest',RandomForestClassifier(300,n_jobs=-1,random_state=0)),('boost',HistGradientBoostingClassifier(random_state=0))):
    m.fit(Xa,ya);rep(n,m)
k=int((ya==0).sum()/(ya==1).sum());Xo,yo=over(Xa,ya,k);m=RandomForestClassifier(300,n_jobs=-1,random_state=0).fit(Xo,yo);rep('forest copied AFTER split',m)
m=HistGradientBoostingClassifier(random_state=0).fit(Xo,yo);rep('boost copied after split',m)
Xw,yw=over(X,y,k);A,B,c,d=train_test_split(Xw,yw,test_size=.3,random_state=0);m=RandomForestClassifier(300,n_jobs=-1,random_state=0).fit(A,c);rep('forest copied BEFORE split (own test)',m,B,d)
# feature selection leak on noise
Z=rng.randn(100,5000);t=rng.randint(0,2,100)
from sklearn.feature_selection import SelectKBest
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import cross_val_score
S=SelectKBest(k=20);print('noise leak wrong',cross_val_score(LogisticRegression(),S.fit_transform(Z,t),t,cv=5).mean(),'right',cross_val_score(make_pipeline(SelectKBest(k=20),LogisticRegression()),Z,t,cv=5).mean())
# L1 L2
from sklearn.preprocessing import StandardScaler
XX=np.hstack([X[:4000],rng.randn(4000,80)]);XX=StandardScaler().fit_transform(XX);yy=(X[:4000,:8]@rng.randn(8)>0).astype(int)
for p in('l1','l2'):
    m=LogisticRegression(penalty=p,C=.02,solver='liblinear').fit(XX,yy);print(p,'nonzero',(abs(m.coef_)>1e-9).sum(),'of 100, small<.01',(abs(m.coef_)<.01).sum())
# boosting rounds
from sklearn.ensemble import GradientBoostingClassifier
g=GradientBoostingClassifier(n_estimators=600,learning_rate=.2,max_depth=5,random_state=0).fit(Xa[:4000],ya[:4000])
for i,(a,b) in enumerate(zip(g.staged_predict_proba(Xa[:4000]),g.staged_predict_proba(Xt))):
    if i+1 in(5,20,60,200,600):print('trees',i+1,'train PR %.2f test PR %.2f logloss %.4f'%(average_precision_score(ya[:4000],a[:,1]),average_precision_score(yt,b[:,1]),log_loss(yt,b[:,1])))
