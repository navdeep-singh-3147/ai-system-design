"""Builds pages/*.html from src/*.md. Runs every ```python run block and prints its real output."""
import re,html,json,subprocess,sys,pathlib,markdown,tempfile
ROOT=pathlib.Path(__file__).resolve().parent.parent;SRC=ROOT/'src';OUT=ROOT/'pages';OUT.mkdir(parents=True,exist_ok=True)
CACHE=ROOT/'tools/run-cache.json';RC=json.loads(CACHE.read_text()) if CACHE.exists() else {}
NAVJS=ROOT/'tools/nav.js'
esc=lambda s:html.escape(s,quote=True)
def md(t):return markdown.markdown(t,extensions=['tables','sane_lists'])
def flow(pid,k,cap,body):
    cols=[];edges=[]
    for l in body.strip().splitlines():
        l=l.strip()
        if l.startswith('col:'):cols.append([[x.strip() for x in n.split('|')] for n in l[4:].split(';;')])
        elif l.startswith('edge:'):edges+=[e.strip() for e in re.split(r',\s*(?=[a-z0-9]+>)',l[5:]) if e.strip()]
    E=[]
    for e in edges:
        m=re.match(r'([a-z0-9]+)>([a-z0-9]+)([\^_]?)(?::(.*))?$',e);assert m,e;E.append(m.groups())
    ci={n[0]:i for i,c in enumerate(cols) for n in c}
    W=[max(max(len(n[1])*7+24,len(n[2])*5.7+20) for n in c) for c in cols]
    gap=[34]*(len(cols)-1)
    for a,b,r,l in E:
        if l and not r and ci[b]==ci[a]+1:gap[ci[a]]=max(gap[ci[a]],len(l)*5.6+26)
    H=51;vg=16;hmax=max(len(c)*H+(len(c)-1)*vg for c in cols)
    top=30 if any(e[2]=='^' for e in E) else 2
    P={};x=2
    for i,c in enumerate(cols):
        h=len(c)*H+(len(c)-1)*vg;y=top+(hmax-h)/2
        for n in c:P[n[0]]=(x,y,W[i],n);y+=H+vg
        x+=W[i]+(gap[i] if i<len(gap) else 0)
    tw=x+2;bot=top+hmax;th=bot+(34 if any(e[2]=='_' for e in E) else 2)
    if tw>890:print('WIDE',pid,cap,round(tw))
    mk=f'mk{pid}{k}'.replace('-','');s='';lab=''
    for a,b,r,l in E:
        xa,ya,wa,_=P[a];xb,yb,wb,_=P[b];tx=ty=0
        if r:
            yy=(top-20) if r=='^' else bot+18;s0=ya if r=='^' else ya+H;s1=(yb-3) if r=='^' else yb+H+3
            ax=xa+wa/2;bx=xb+wb/2;d=f'M{ax:.1f} {s0:.1f}V{yy:.1f}H{bx:.1f}V{s1:.1f}';tx=(ax+bx)/2;ty=yy+3.5
        elif ci[a]==ci[b]:
            ax=xa+wa/2;dn=yb>ya;d=f'M{ax:.1f} {ya+H if dn else ya:.1f}V{yb-3 if dn else yb+H+3:.1f}';tx=ax+4+len(l or "")*2.8;ty=(ya+yb+H)/2+3
        elif ci[b]>ci[a]:
            x1=xa+wa+2;x2=xb-3;y1=ya+H/2;y2=yb+H/2;m=(x1+x2)/2
            d=f'M{x1:.1f} {y1:.1f}H{x2:.1f}' if abs(y1-y2)<1 else f'M{x1:.1f} {y1:.1f}C{m:.1f} {y1:.1f} {m:.1f} {y2:.1f} {x2:.1f} {y2:.1f}'
            tx=m;ty=(y1+y2)/2-(6 if abs(y1-y2)<1 else -3)
        else:raise SystemExit(f'back edge needs _ or ^: {a}>{b}')
        s+=f'<path class="ed" d="{d}" marker-end="url(#{mk})"/>'
        if l:lab+=f'<text class="el" x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle">{esc(l)}</text>'
    for i,(X,Y,w,n) in P.items():
        s+=f'<g class="nd n-{n[3]}" data-t="{esc(n[1])}" data-d="{esc(n[4])}"{"".join(f' data-{k}="{esc(v)}"' for k,v in zip("wox",n[5:]) if v)}><rect x="{X:.1f}" y="{Y:.1f}" width="{w:.1f}" height="{H}" rx="9"/><text class="nt" x="{X+w/2:.1f}" y="{Y+22:.1f}" text-anchor="middle">{esc(n[1])}</text><text class="ns" x="{X+w/2:.1f}" y="{Y+37:.1f}" text-anchor="middle">{esc(n[2])}</text></g>'
    return f'<figure class="ix flow"><div class="fs"><svg viewBox="0 0 {tw:.0f} {th:.0f}" style="width:{tw:.0f}px" role="img" aria-label="{esc(cap)}"><defs><marker id="{mk}" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M1 1L7 4L1 7" class="ah"/></marker></defs>{s}{lab}</svg></div><figcaption>{esc(cap)}</figcaption></figure>'
def run(code):
    if code in RC:return RC[code]
    with tempfile.TemporaryDirectory() as d:
        r=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,timeout=240,cwd=d)
    if r.returncode:raise SystemExit(r.stderr+code[:200])
    RC[code]=r.stdout;return r.stdout
RAW=[None]
from terms import T
ST=ROOT/'story'
TR=re.compile(r'(?<![\w-])(?:'+'|'.join(f'(?P<t{i}>{p})' for i,(p,_,_) in sorted(enumerate(T),key=lambda x:-len(x[1][0])))+r')(?![\w-])',re.I)
SKIP={'header','small','pre','code','a','button','summary','h2','h3','h4','svg','script','th','figure','textarea'}
def terms(h):
    """Marks the first use of each technical word, so that a tap explains it."""
    seen=set();out=[];deep=0
    for part in re.split(r'(<[^>]+>)',h):
        if part.startswith('<'):
            m=re.match(r'</?(\w+)',part)
            if m and m.group(1) in SKIP and not part.endswith('/>'):deep+=-1 if part[1]=='/' else 1
            out.append(part);continue
        if deep:out.append(part);continue
        def f(m):
            i=int(m.lastgroup[1:]);
            if i in seen:return m.group(0)
            seen.add(i);return f'<button type="button" class="tm" data-n="{esc(T[i][1])}" data-x="{esc(T[i][2])}">{m.group(0)}</button>'
        out.append(TR.sub(f,part))
    return ''.join(out)
G={'prefill':'reading the prompt','decode':'writing the answer word by word','KV cache':"the model's notes about the text so far",'replica':'one full copy of the model with its GPUs','replicas':'full copies of the model, each with its own GPUs','p95':'95 of 100 requests are faster than this','p99':'99 of 100 requests are faster than this','router':'the part that chooses a copy of the model','gateway':'the entrance that checks each request','quota':'the share that a team is guaranteed','checkpoint':'a saved state of the work','throughput':'work done per second for all users','backfill':'small jobs use reserved servers in the meantime','heartbeat':'a regular "I am alive" message','manifest':'the list of all pieces with their fingerprints','hash':'a fingerprint of the data','tracker':'the part that knows who has which piece','uplink':'the cable from one rack to the others','lease':'permission to work on something for a short time','epoch':'a number that rises with each start','weights':'the numbers that make up the model','engine':'the program that runs the model on the GPU'}
OWN={'llm-basics':{'prefill','decode','KV cache'},'capacity':{'replica','replicas'},'kv-batching':{'KV cache'},'answer-method':{'p95','p99'},'case-gpu-scheduler':{'checkpoint','backfill','epoch','quota','heartbeat'},'case-weights':{'manifest','hash','tracker'}}
def gloss(pid,h):
    if pid in('glossary','coding-practice'):return h
    done=set(OWN.get(pid,()));out=[];st=[]
    toks=re.split(r'(<[^>]+>)',h)
    for i,x in enumerate(toks):
        if x.startswith('<'):
            m=re.match(r'<(/?)(\w+)([^>]*)>',x)
            if m and m.group(2) in('p','li','td','th','div','ol','ul','strong','em','a','pre','h2','h3','h4','summary','figure','blockquote','section','button','code'):
                if m.group(1):
                    while st and st.pop()[0]!=m.group(2):pass
                else:st.append((m.group(2),m.group(3)))
            out.append(x);continue
        tags=[t for t,_ in st];cls=' '.join(c for _,c in st)
        ok=('p' in tags or 'li' in tags) and not set(tags)&{'td','th','pre','h2','h3','h4','summary','figure','a','strong','em','code','blockquote'} and not re.search(r'live|say|refs|"tn|lvl|keys|story',cls)
        if ok:
            t=x.strip();k=next((n for n in G if n.lower()==t.lower()),None)
            nxt=''.join(y for y in toks[i+1:i+6] if not y.startswith('<'))[:12]
            if k and k.rstrip('s') not in done and k not in done and '(' not in nxt[:3] and re.match(r'[.,;:]|\s(is|are|and|has|have|can|gets|takes|needs|grows|holds)\b',nxt) and 'tm' in cls:
                done|={k,k.rstrip('s')};out.append(x);out.append('\0'+G[k]);continue
        out.append(x)
    s=''.join(out)
    return re.sub(r'\0([^<]*)</button>',lambda m:f'</button> <span class="gl">({m.group(1)})</span>',s)
def story(pid):
    p=ST/f'{pid}.txt'
    if not p.exists():return {}
    return {a.split('\n',1)[0].strip():a.split('\n',1)[1].strip() for a in re.split(r'^# ',p.read_text(),flags=re.M) if a.strip()}
def page(p):
    t=p.read_text();pid=p.stem;hold=[];k=[0]
    def H(s):hold.append(s);return f'\n\nHOLD{len(hold)-1}X\n\n'
    meta,t=t.split('\n---\n',1);M=dict(l.split(': ',1) for l in meta.strip().splitlines())
    def code(m):
        lang,rn,f,c=m.group(1),m.group(2),re.sub(r'^file="(.*)"$|^file="([^"]*)"\s*(.*)$',lambda x:x.group(1) or (x.group(2)+' '+x.group(3)),(m.group(3) or '').strip()),m.group(4).rstrip('\n')
        s=f'<pre data-lang="{lang}" data-file="{esc(f.strip())}"><code>{html.escape(c,quote=False)}</code></pre>'
        if rn:s+=f'<pre data-lang="text" data-file="Output"><code>{html.escape(run(c).rstrip(),quote=False)}</code></pre>'
        return H(s)
    t=re.sub(r'^```(\w+)( run)?(?: ([^\n]*))?\n(.*?)^```$',code,t,flags=re.S|re.M)
    def fl(m):k[0]+=1;return H(flow(pid,k[0],m.group(1).strip(),m.group(2)))
    t=re.sub(r'^@flow ([^\n]*)\n(.*?)^@end$',fl,t,flags=re.S|re.M)
    t=re.sub(r'^@html\n(.*?)^@end$',lambda m:H(m.group(1)),t,flags=re.S|re.M)
    def box(m):
        c,h,b=m.group(1),(m.group(2) or '').strip(),m.group(3)
        if c=='q':return H(f'<details class="qa"><summary><span>{esc(h)}</span></summary><div>{md(b)}</div></details>')
        if c=='live':
            N={'I':('i','Interviewer'),'Y':('y','You'),'N':('n','What just happened')};o=''
            for l in b.strip().splitlines():
                a,x=l.split(': ',1);o+=f'<div class="tn {N[a][0]}"><b>{N[a][1]}</b>{md(x)}</div>'
            return H(f'<div class="live"><h4>{esc(h)}</h4>{o}</div>')
        if c=='interview':
            q=[]
            for part in b.split('\n---\n'):
                d=dict(l.split(': ',1) for l in part.strip().splitlines());assert set(d)=={'T','Q','W','S','N'},d
                q.append({'t':int(d['T']),**{k.lower():md(d[k])[3:-4].strip('"') if k in 'WS' else md(d[k])[3:-4] for k in 'QWSN'}})
            RAW[0]=q
            return H('<h2>Live interview</h2><p>Try this before you read the page, and again after it. The interviewer speaks, you answer aloud, and only then open the strong answer. The clock starts with your first answer.</p><div class="w"><header>Live interview<small>'+str(len(q))+' questions, 45 minutes</small></header><div class="wb" id="ivUI"></div></div><script type="application/json" id="ivData">'+json.dumps(q,ensure_ascii=False).replace('</','<\\/')+'</script>')
        if c=='more':return H(f'<details class="qa more"><summary><span>{esc(h)}</span></summary><div>{md(b)}</div></details>')
        if c in('why','alt'):return H(f'<div class="{c}"><h4>{esc(h or dict(why="Why this choice",alt="What else you could do")[c])}</h4>{md(b)}</div>')
        if c=='steps':return H(re.sub('<ol>','<ol class="walk">',md(b),count=1))
        if c=='refs':return H(re.sub('<ol>','<ol class="refs">',md(b),count=1))
        return H(f'<div class="{c}"><h4>{esc(h or "Say it in the interview")}</h4>{md(b)}</div>')
    t=re.sub(r'^@(q|say|note|warn|keys|tip|steps|refs|more|why|alt|live|story|interview)(?: ([^\n]*))?\n(.*?)^@end$',box,t,flags=re.S|re.M)
    mins={'must':0,'extra':0};seen=[]
    def lvl(m):
        k,v=m.group(2),int(m.group(3) or 0);mins[k]+=v;seen.append(k)
        return f'{m.group(1)}\n\n'+H(f'<div class="lvl {k}">{"Must know" if k=="must" else "Extra depth"}'+(f'<span>about {v} min to say</span>' if v else '')+'</div>').strip()+'\n'
    t=re.sub(r'^(## .*?) \{(must|extra)(?:\|(\d+))?\}$',lvl,t,flags=re.M)
    if pid.startswith('case-'):
        n=[0]
        def num(m):n[0]+=1;return f'## {n[0]}. '+m.group(1)
        t=re.sub(r'^## (?:\d+\. )?(.*)$',num,t,flags=re.M)
    h=md(t).replace('<table>','<table class="stack">')
    for _ in range(3):h=re.sub(r'<p>HOLD(\d+)X</p>|HOLD(\d+)X',lambda m:hold[int(m.group(1) or m.group(2))],h)
    SY=story(pid)
    if SY:
        h=h.replace('<div id="lvUI"></div>','');parts=re.split(r'(?=<h2>)',h);o=[parts[0]];words=0
        for x in parts[1:]:
            h2=re.match(r'<h2>(.*?)</h2>',x);rest=x[h2.end():].lstrip()
            key=html.unescape(re.sub('<[^>]+>','',re.sub(r'^\d+\. ','',h2.group(1))))
            lv=re.match(r'<div class="lvl.*?</div>',rest);tag=lv.group(0) if lv else '';rest=rest[len(tag):]
            assert key in SY,(pid,key);txt=SY.pop(key);words+=len(txt.split())
            o.append(f'<section class="sec{" xtra" if "lvl extra" in tag else ""}">{h2.group(0)}<div class="plain">{terms(md(txt))}</div><button type="button" class="opn">Show the details</button><div class="body">{tag}{terms(rest)}</div></section>')
        assert not SY,SY
        h=f'<div id="lvUI" data-w="{words}"></div>'+''.join(o)
    else:
        if seen:
            parts=re.split(r'(?=<h2>)',h)
            h=''.join(f'<section class="xtra">{x}</section>' if '<div class="lvl extra">' in x[:260] else x for x in parts)
        h=terms(h)
    assert 'HOLD' not in h and not re.search(r'\n@(flow|end|html|q|say|note|warn|keys|tip|steps|refs)\b',h),pid
    h=re.sub(r'<a href="(https?://[^"]+)"',r'<a target="_blank" rel="noopener" href="\1"',h)
    if pid=='glossary':h=re.sub(r'<button type="button" class="tm"[^>]*>(.*?)</button>',r'\1',h)
    ms=''.join(f'<span>{esc(x)}</span>' for x in M.get('meta','').split(' ;; ') if x)
    OUT.joinpath(pid+'.html').write_text(f'<header class="ph"><div class="eb">{esc(M["group"])}</div><h1>{esc(M["title"])}</h1><p class="lead">{esc(M["lead"])}</p><div class="meta">{ms}</div></header>\n{h}\n')
    return pid,[html.unescape(re.sub('<[^>]+>','',x)) for x in re.findall(r'<h[23]>(.*?)</h[23]>',h)],set(re.findall(r'href="#([\w-]+)"',h)),len(re.sub('<[^>]+>',' ',h).split())
GENERIC={'Spot the mistake','Research and sources','Check yourself','Decisions to remember','What goes wrong in production','The question behind this page','What to ask','Live interview','Requirements','The answer in one minute','The question','Which technology, and why','Targets, and what each one decides','Architecture','Edge cases on this path','Special cases on this path','How big is it?','Rolling it out','Failures','How answers differ by level','Follow-up questions','The 45 minutes on this question','Decision log','Your turn: review this design','How do you know that it is good?','How do you know that it works?','One question, start to finish','One task, start to finish'}
def searchindex():
    """search.json: [kind, page, name, jump, other names, words in the text]. Kinds: 0 page, 1 section, 2 question, 5 term, 6 section that every page has.
    Only the words are stored, not the text. A '+' after a word: it is there three times or more."""
    import names,html as HT,unicodedata
    from collections import Counter
    nav=re.findall(r"\['([\w-]+)','((?:[^'\\]|\\.)+)'\]",NAVJS.read_text());ids={i for i,_ in nav}
    assert not set(names.PAGES)-ids,('names.py: unknown page',set(names.PAGES)-ids)
    assert not set(names.TERMS)-{t[1] for t in T},('names.py: unknown term',set(names.TERMS)-{t[1] for t in T})
    norm=lambda s:re.sub(r'[^a-z0-9]+',' ',re.sub('[\u0300-\u036f]','',unicodedata.normalize('NFKD',s.lower())).replace('neighbor','neighbour').replace('behavior','behaviour').replace('τ','tau')).split()
    stem=lambda w:w[:-1] if len(w)>3 and re.search('[^s]s$',w) else w
    stop=set('a an and are as at be but by can for from has have if in into is it its no not of on one or so than that the then there they this to two use was what when which with you your'.split())
    plain=lambda h:re.sub(r'\s+',' ',HT.unescape(re.sub('<[^>]+>','',h))).strip()
    def words(h,t=''):
        x=HT.unescape(re.sub('<[^>]+>',' ',re.sub(r'<(script|style)\b.*?</\1>',' ',h,flags=re.S)));skip={stem(w) for w in norm(t)}
        c=Counter(stem(w) for w in norm(x) if len(w)>1 and not w.isdigit() and w not in stop)
        return ' '.join(w+('+' if n>2 else '') for w,n in sorted(c.items()) if w not in skip)
    E=[]
    for p,t in nav:
        h=(OUT/(p+'.html')).read_text();h1=plain(re.search(r'<h1[^>]*>(.*?)</h1>',h,re.S)[1]);n=re.match(r'(\d+) · ',t)
        also=([h1] if norm(h1)!=norm(t) else [])+([f'design {n[1]}'] if n else [])+names.PAGES.get(p,[])
        qs=re.findall(r'<details class="qa[^"]*"><summary><span>(.*?)</span></summary>(.*?)</details>',h,re.S)
        parts=re.split(r'(<h[23]\b[^>]*>.*?</h[23]>)',re.sub(r'<details class="qa.*?</details>',' ',h,flags=re.S))
        E.append([0,p,t,'',also,words(parts[0],t)])
        for a,c in zip(parts[1::2],parts[2::2]):
            j=plain(a);s=re.sub(r'^\d+\. ','',j)
            E.append([6 if s in GENERIC else 1,p,s,j,[],words(c,s)])
        for q,a in qs:E.append([2,p,plain(q),plain(q),[],words(a,plain(q))])
    for _,n,x in T:E.append([5,'',n,x,names.TERMS.get(n,[]),''])
    f=OUT/'search.json';f.write_text(json.dumps({'e':E},ensure_ascii=False,separators=(',',':')));print('search:',len(E),'entries',f.stat().st_size//1024,'KB')
if __name__=='__main__':
    rows='\n'.join(f'| **{n}** | {x} |' for _,n,x in sorted(T,key=lambda t:t[1].lower()))
    SRC.joinpath('glossary.md').write_text(f'''group: Reference
title: Technical terms
lead: The terms that are special to LLM serving and GPU scheduling, each in one or two plain sentences. On the other pages you can also tap a word with a dotted line.
---
## All words
| Word | In plain language |
|---|---|
{rows}
''')
    heads={};links={}
    for p in sorted(SRC.glob('*.md')):
        a,b,c,w=page(p);heads[a]=b;links[a]=c;print(a,w)
    CACHE.write_text(json.dumps(RC))
    for a,c in links.items():
        for x in c-set(heads):print('BROKEN LINK',a,'->',x)
    searchindex()
