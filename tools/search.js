/* ================= search: pages, sections, questions, terms, other names, page text; small typing mistakes are allowed ================= */
let IX=null,jump=null,sQ=0;
const sNorm=s=>s.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'').replace(/neighbor/g,'neighbour').replace(/behavior/g,'behaviour').replace(/τ/g,'tau').replace(/[^a-z0-9]+/g,' ').trim(),sStem=w=>w.length>3&&/[^s]s$/.test(w)?w.slice(0,-1):w,sTok=s=>sNorm(s).split(' ').filter(Boolean).map(sStem);
const SSTOP=new Set('a an and are but by can do does for how i in is it me my of on or should show the to vs versus what when where which why with you'.split(' '));
const sLoad=async()=>{if(IX)return IX;let d;try{const r=await fetch('pages/search.json');if(!r.ok)return null;d=await r.json()}catch(e){return null}
const V=new Set(),E=d.e.map(([k,p,t,j,also,body])=>{const pg=PAGES.find(x=>x.id===p)||{t:'',g:''},T=sTok(t),A=also.map(x=>[sNorm(x),sTok(x)]),aw=new Set(A.flatMap(x=>x[1]));[...T,...aw].forEach(w=>V.add(w));
const b=new Map((body?body.split(' '):[]).map(w=>w.endsWith('+')?[w.slice(0,-1),1.9]:[w,1.5]));
return {k,p,t,j,pg,also:n=>also.find(x=>sNorm(x)===n)||n,n:sNorm(t),T,A,aw:[...aw],ctx:new Set([...sTok(pg.t),...sTok(pg.g)]),b,bl:[...b.keys()],g:sNorm(t).replace(/ /g,''),ag:A.map(x=>x[0].replace(/ /g,''))}});
const B=new Set(E.flatMap(e=>e.bl));return IX={E,V:[...V],B,BL:[...B]}};
/* edits between two words: a swap of two letters counts as one */
const sDist=(a,b,m)=>{if(Math.abs(a.length-b.length)>m)return 9;let p2=null,p=[...Array(b.length+1).keys()];for(let i=1;i<=a.length;i++){const c=[i];for(let j=1;j<=b.length;j++){c[j]=Math.min(p[j]+1,c[j-1]+1,p[j-1]+(a[i-1]===b[j-1]?0:1));if(p2&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])c[j]=Math.min(c[j],p2[j-2]+1)}p2=p;p=c}return p[b.length]};
/* how well one word fits: name 10, other name 8.5, begin of a name 7, page or group 3, text under 2 */
const sWord=(e,w)=>{if(e.T.includes(w))return 10;if(e.aw.includes(w))return 8.5;if(w.length>1&&e.T.some(x=>x.startsWith(w)))return 7;if(w.length>1&&e.aw.some(x=>x.startsWith(w)))return 5.5;if(e.ctx.has(w))return 3;if(e.b.has(w))return e.b.get(w);return w.length>3&&e.bl.some(x=>x.startsWith(w))?.8:0};
const sFind=(ix,q)=>{const n=sNorm(q);let W=sTok(q);const C=W.filter(w=>!SSTOP.has(w));if(C.length)W=C;if(!W.length)return {H:[],fix:''};const g=n.replace(/ /g,'');
const known=w=>ix.V.some(x=>x===w||x.startsWith(w))||ix.B.has(w)||(w.length>3&&ix.BL.some(x=>x.startsWith(w)))||ix.E.some(e=>e.g===g||e.ag.includes(g));let fix=false;
W=W.map(w=>{if(w.length<4||/^\d+$/.test(w)||known(w))return w;const m=w.length>6?2:1;let b=null,bd=m+1;for(const x of ix.V){const d=sDist(w,x,m);if(d<bd||d===bd&&b&&d<=m&&x[0]===w[0]&&b[0]!==w[0]){bd=d;b=x}}if(b){fix=true;return b}return w});
const fq=fix?W.join(' '):n,fg=fq.replace(/ /g,'');
const run=miss=>ix.E.map(e=>{let s=0,z=0,low=99;const whole=fg.length>2&&(e.g===fg||e.ag.includes(fg));for(const w of W){const v=sWord(e,w);if(!v&&!whole)z++;s+=v;if(v)low=Math.min(low,v)}if(z>miss)return null;s/=W.length;
const txt=low<2&&!whole;if(e.n===fq||e.g===fg)s+=14;else if(e.A.some(x=>x[0]===fq)||e.ag.includes(fg))s+=10;else if(e.n.startsWith(fq+' '))s+=7;else if((' '+e.n+' ').includes(' '+fq+' '))s+=5;else if(W.length>1&&e.A.some(x=>x[0].includes(fq)))s+=4;
s+=[2.5,.8,.2,0,0,1.5,-2][e.k]-Math.min(e.T.length,12)*.08-z*4;return {e,s,txt,z}}).filter(Boolean).filter(h=>!(h.e.k===5&&h.txt)).sort((a,b)=>a.z-b.z||a.txt-b.txt||b.s-a.s);
let H=run(0);if(H.length<5&&W.length>1)H=[...H,...run(W.length>3?2:1).filter(h=>h.z&&h.z<W.length).slice(0,12)];let defs=0;H=H.filter(h=>h.e.k!==5||++defs<3);
return {H:H.slice(0,30),fix:fix?W.join(' '):''}};
const sMark=(t,W)=>{const o=esc(t),L=W.filter(w=>w.length>1).sort((a,b)=>b.length-a.length);return L.length?o.replace(new RegExp(`(?<!&)\\b(${L.join('|')})`,'gi'),'<mark>$1</mark>'):o};
const sDraw=async()=>{const q=$('search').value.trim(),my=++sQ;if(q.length<2){$('nav').hidden=false;$('hits').innerHTML='';return}$('nav').hidden=true;const ix=await sLoad();if(my!==sQ)return;
if(!ix){$('hits').innerHTML='<p>The search could not be loaded. Reload the page to try again.</p>';return}
const {H,fix}=sFind(ix,q),W=(fix?fix.split(' '):sTok(q)).filter((w,i,a)=>!SSTOP.has(w)||a.every(x=>SSTOP.has(x)));let sep='';
$('hits').innerHTML=(fix?`<p>Showing results for <b>${esc(fix)}</b></p>`:'')+(H.length?H.map(({e,txt,z})=>{let h='';const n=z?'Some of the words':txt?'In the text':'';if(n&&n!==sep)h=`<p class="sx">${n}</p>`;sep=n||sep;
if(e.k===5)return h+`<div class="sdef"><b>${sMark(e.t,W)}</b>${esc(e.j)}</div>`;
const via=!txt&&!W.every(w=>e.T.some(x=>x.startsWith(w)))&&e.A.find(x=>W.every(w=>x[1].some(y=>y.startsWith(w)))),where=e.k===0?e.pg.g.replace(': ',' · '):(e.k===2?'Question · ':'')+e.pg.t;
return h+`<a href="#${e.p}" data-h="${esc(e.j)}"${txt?` data-w="${esc(W.join(' '))}"`:''}>${sMark(e.t,W)}<small>${via?'Covers: '+esc(e.also(via[0]))+' · ':''}${esc(where)}</small></a>`}).join(''):`<p>Nothing found for “${esc(q)}”. Try a shorter word or another name.</p>`);$('side').querySelector('.sidein').scrollTop=0};
$('search').addEventListener('input',sDraw);$('search').addEventListener('focus',()=>{sLoad()},{once:true});
$('search').addEventListener('keydown',e=>{const L=[...$('hits').querySelectorAll('a')];if(e.key==='Enter'&&L[0]){e.preventDefault();L[0].click()}else if(e.key==='ArrowDown'&&L[0]){e.preventDefault();L[0].focus()}else if(e.key==='Escape'){$('search').value='';sDraw()}});
$('hits').addEventListener('keydown',e=>{const L=[...$('hits').querySelectorAll('a')],i=L.indexOf(document.activeElement);if(e.key==='ArrowDown'){e.preventDefault();(L[i+1]||L[0]).focus()}else if(e.key==='ArrowUp'){e.preventDefault();(i>0?L[i-1]:$('search')).focus()}});
document.addEventListener('keydown',e=>{if(e.key==='/'&&!e.metaKey&&!e.ctrlKey&&!/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)){e.preventDefault();setNav(true);$('search').focus();$('search').select()}});
$('hits').addEventListener('click',e=>{const a=e.target.closest('a');if(!a)return;jump={h:a.dataset.h||'',w:a.dataset.w||''};if(innerWidth<1024)setNav(false);if(location.hash===a.getAttribute('href')){e.preventDefault();land()}});
/* go to the section or question. For a hit in the text, go to the word itself and show it for a moment */
const land=()=>{if(!jump)return;const {h,w}=jump,A=$('art'),sp=s=>s.replace(/\s+/g,' ').trim();jump=null;
const heads=[...A.querySelectorAll('h1,h2,h3')],qs=[...A.querySelectorAll('details.qa>summary>span')];
let t=h?heads.find(x=>x.tagName!=='H1'&&sp(x.dataset.src||x.textContent)===h)||qs.find(x=>sp(x.textContent)===h):heads[0];if(!t)return;
if(t.closest('.xtra')&&A.classList.contains('mustonly'))A.querySelector('#lvUI [data-v="0"]')?.click();
const d=t.closest('details');if(d)d.open=true;let to=h?t:null;
if(w){const L=w.split(' ').map(x=>x.replace(/\W/g,'')).filter(Boolean),end=d?null:heads[heads.indexOf(t)+1],R=document.createTreeWalker(d||A,NodeFilter.SHOW_TEXT);let n,best=null,bs=0;
while(n=R.nextNode()){if(!(t.compareDocumentPosition(n)&4))continue;if(end&&!(end.compareDocumentPosition(n)&2))break;const el=n.parentElement.closest('p,li,tr,blockquote,pre,h4');if(!el||!d&&el.closest('details')||!el.offsetParent)continue;const x=sNorm(el.textContent),c=L.filter(y=>new RegExp('\\b'+y).test(x)).length;if(c>bs){bs=c;best=el;if(c===L.length)break}}
if(best){A.querySelectorAll('.sfl').forEach(x=>x.classList.remove('sfl'));to=best;best.classList.add('sfl');setTimeout(()=>best.classList.remove('sfl'),2600)}}
if(to)to.scrollIntoView(to===t?{}:{block:'center'});else scrollTo(0,0)};
