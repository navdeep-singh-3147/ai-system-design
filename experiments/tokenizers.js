const o=require('gpt-tokenizer/cjs/encoding/o200k_base'),c=require('gpt-tokenizer/cjs/encoding/cl100k_base');
const S=['strawberry',' strawberry','1234567','1,234,567','3.14159','unbelievable','Bengaluru',' Bengaluru','lowest','low','est','    return x','\n    return x','\n\n\n\n'];
for(const s of S)console.log(JSON.stringify(s),'o200k',o.encode(s).map(t=>o.decode([t])),'cl100k',c.encode(s).map(t=>c.decode([t])));
const T={English:'The parcel will arrive tomorrow between nine and eleven. Please keep the invoice ready, because the driver needs your signature.',
Hindi:'पार्सल कल नौ से ग्यारह बजे के बीच पहुँचेगा। कृपया चालान तैयार रखें, क्योंकि ड्राइवर को आपके हस्ताक्षर चाहिए।',
Tamil:'பார்சல் நாளை ஒன்பது முதல் பதினொரு மணிக்குள் வந்து சேரும். ஓட்டுநருக்கு உங்கள் கையொப்பம் தேவை என்பதால், விலைப்பட்டியலைத் தயாராக வைத்திருக்கவும்.',
Hinglish:'Parcel kal nau se gyarah baje ke beech pahunchega. Please invoice ready rakhiye, kyunki driver ko aapke signature chahiye.',
German:'Das Paket kommt morgen zwischen neun und elf Uhr. Bitte halten Sie die Rechnung bereit, weil der Fahrer Ihre Unterschrift braucht.'};
for(const k in T)console.log(k,'words',T[k].split(/\s+/).length,'chars',T[k].length,'bytes',Buffer.byteLength(T[k]),'o200k',o.encode(T[k]).length,'cl100k',c.encode(T[k]).length);
const rows=[...Array(20)].map((_,i)=>({order_id:20931+i,status:'in_transit',city:'Mumbai',amount:1499.0+i}));
const f={pretty:JSON.stringify(rows,null,2),compact:JSON.stringify(rows),csv:'order_id,status,city,amount\n'+rows.map(r=>Object.values(r).join(',')).join('\n')};
for(const k in f)console.log(k,o.encode(f[k]).length);
const code='def add(a, b):\n    """Add two numbers."""\n    return a + b\n';console.log('code',o.encode(code).length,o.encode(code).map(t=>o.decode([t])));
console.log('emoji',o.encode('👩‍💻').length,o.encode('🙂').length,o.encode('🙂').map(t=>[...o.decode([t])]));
for(const s of ['2026-12-31','31/12/2026','4500088213','INC-88213'])console.log(s,o.encode(s).map(t=>o.decode([t])));
