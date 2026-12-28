'use strict';
const $=id=>document.getElementById(id), D=JSON.parse($('data').textContent), S=D.summary;
const ids=S.ids, labels=S.labels, pages=['Validation Overview','Decision Inspector','Traceability Explorer','Experiment Lab','Correction & Revalidation','Research & Evidence'];
const presets={'Native baseline':'native','One discrepancy':'100000','Several discrepancies':'111000','Observation unavailable':'200000','Mixed outcomes':'120010','All unavailable':'222222','Reference restored':'restored','Empty plan':'empty'};
let key='native', view=0, pos=0, scene=-1, zoom=1, review='', filters=['','','',''];
const main=$('main');
function el(parent,tag,value='',cls=''){
 const n=document.createElement(tag);n.textContent=value;n.className=cls;parent.append(n);return n;
}
const box=(p,c='row')=>el(p,'div','',c), note=(p,t)=>el(p,'div',t,'notice');
function button(p,t,fn,id='',cls=''){
 const b=el(p,'button',t,cls);if(id)b.id=id;b.onclick=fn;return b;
}
function select(p,id,items,value,fn,title=id){
 const n=el(p,'select');n.id=id;n.setAttribute('aria-label',title);
 const entries=Object.entries(items);
 if(id==='profile'){
 const names=Object.values(presets),rank=k=>names.includes(k)?names.indexOf(k):names.length;
 entries.sort(([a],[b])=>rank(a)-rank(b)||a.localeCompare(b));
 }
 for(const [k,t] of entries)n.add(new Option(t,k));
 n.value=value;n.onchange=()=>fn(n.value);return n;
}
const options=a=>Object.fromEntries(a.map(k=>[k,k]));
const badge=(p,s)=>el(p,'span',s,'badge '+s);
function table(p,heads,rows,id='',highlight=()=>false){
 const t=el(box(p,'wrap'),'table');t.id=id;
 const h=el(el(t,'thead'),'tr');heads.forEach(x=>el(h,'th',x));
 const body=el(t,'tbody');
 rows.forEach((r,i)=>{const tr=el(body,'tr','',highlight(i)?'selected':'');
 r.forEach(x=>{const cell=el(tr,'td');if(typeof x==='function')x(cell);else cell.textContent=x})});
}
function get(k){
 if(k==='empty')return [];
 if(k==='native'||k==='restored')return ids.map(i=>D[k][i]);
 return D.profiles[k].map(i=>D.bank[i]);
}
const rate=(a,b)=>b?Number((100*a/b).toFixed(1))+'% ('+a+'/'+b+')':'N/A';
function stats(rows){
 const [p,f,e]=labels.map(l=>rows.filter(r=>r.status===l).length);
 return {Planned:rows.length,PASS:p,FAIL:f,ERROR:e,Coverage:rate(p+f,rows.length),Satisfaction:rate(p,p+f)};
}
function cards(p,obj){
 const g=box(p,'grid');
 for(const [k,v] of Object.entries(obj)){const n=el(g,'div',k,'stat');el(n,'b',v).dataset.metric=k}
}
function summary(p,rows,extras={}){
 const a=stats(rows);cards(p,{...a,...extras});
 const bar=box(p,'bar');labels.forEach((l,i)=>{const n=box(bar,'');n.style.width=100*a[l]/(rows.length||1)+'%';n.style.background=['#13966f','#d94759','#d89b25'][i]});
}
function choose(k,v=view,i=0){
 key=k;view=v;pos=i;review='';filters=['','','',''];render()
}
function reset(){scene=-1;$('tour').hidden=true;zoom=1;choose('native',0)}
function csv(rows){
 if(!rows.length)return '';
 function quote(x){let s=String(x??'');if(/^\s*[=+@-]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'}
 return [Object.keys(rows[0]),...rows.map(r=>Object.values(r))].map(a=>a.map(quote).join(',')).join('\r\n');
}
function download(name,value){
 const a=document.createElement('a');a.download=name;
 a.href=URL.createObjectURL(new Blob([name.endsWith('csv')?csv(value):JSON.stringify(value,null,2)]));
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
function render(){
 const focused=document.activeElement.id;
 main.replaceChildren();$('nav').replaceChildren();$('tools').replaceChildren();
 pages.forEach((x,i)=>button($('nav'),x,()=>choose(key,i,pos),'tab'+i,i===view?'active':''));
 const tools=$('tools'), rows=get(key);
 select(tools,'profile',{...Object.fromEntries(Object.entries(presets).map(([a,b])=>[b,a])),...Object.fromEntries(Object.keys(D.profiles).filter(k=>!Object.values(presets).includes(k)).map(k=>[k,'P'+k]))},key,k=>choose(k));
 el(tools,'strong',D.profiles[key]?'P'+key+' · Synthetic replay':key==='empty'?'UNTESTED':key==='native'?'Native M6 observations':'Restored M6 reference');
 button(tools,'Reset',reset,'reset');
 button(tools,'Scenario JSON',()=>download('scenario.json',{key,rows}),'export');
 button(tools,'Present',()=>tour(0),'present','primary');
 el(main,'h1',pages[view]);
 if(!rows.length){note(main,'UNTESTED • No planned cases. Coverage and satisfaction N/A.');summary(main,[]);return}
 [overview,inspect,trace,lab,restore,research][view](rows);
 if(focused)$(focused)?.focus({preventScroll:true});
}
function filtered(rows){
 return rows.filter(r=>['status','kind','interface'].every((k,i)=>!filters[i]||r[k]===filters[i])&&r.id.toLowerCase().includes(filters[3].toLowerCase()))
}
function listing(p,rows){
 const subset=filtered(rows);
 table(p,['Case','Policy','Expected','Observed','Verdict','Origin','Evidence'],subset.map(r=>[r.id,r.kind,r.expected,r.actual,c=>badge(c,r.status),r.origin,c=>button(c,'Inspect',()=>choose(key,1,ids.indexOf(r.id)))]),'cases',i=>subset[i].status!=='PASS');
 if(!subset.length)el(p,'p','No matching cases');
}
function overview(rows){
 summary(main,rows,{'Review only':Object.values(D.links).filter(x=>!x.cases.length).length,Evidence:rate(rows.filter(r=>r.evidence).length,ids.length)});
 const p=el(main,'article'),f=box(p);
 ['Verdicts','Policies','Interfaces'].forEach((t,i)=>select(f,'filter'+i,{'':'All '+t,...options([...new Set(rows.map(r=>r[['status','kind','interface'][i]]))])},filters[i],v=>{filters[i]=v;render()}));
 const q=el(f,'input');q.placeholder='Search case ID';q.id='query';q.value=filters[3];q.oninput=()=>{filters[3]=q.value;render()};
 button(f,'Table CSV',()=>download('cases.csv',filtered(rows)),'csv');
 listing(p,rows);
 note(main,'Coverage counts conclusive observations. Satisfaction counts PASS among conclusive cases. ERROR remains unresolved. No physical enforcement.');
}
function svg(p,w,h,title){
 const a=document.createElementNS('http://www.w3.org/2000/svg','svg');
 a.setAttribute('viewBox','0 0 '+w+' '+h);a.setAttribute('aria-label',title);p.append(a);return a
}
function shape(a,t,attrs,label=''){
 const n=document.createElementNS(a.namespaceURI,t);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);n.textContent=label;a.append(n);return n
}
function node(a,x,y,w,title,active){
 shape(a,'rect',{x,y,width:w,height:36,rx:7,fill:active?'#075d63':'#e7eff7'});
 shape(a,'text',{x:x+w/2,y:y+23,'text-anchor':'middle',fill:active?'white':'#415870','font-size':13},title)
}
function picker(p,rows){
 select(p,'case',Object.fromEntries(rows.map((r,i)=>[i,r.id+' · '+r.kind])),pos,i=>choose(key,view,+i));
 for(const [n,d] of [['Previous case',-1],['Next case',1]])button(p,n,()=>choose(key,view,(pos+d+ids.length)%ids.length));
}
function inspect(rows){
 const r=rows[pos],f=box(main);picker(f,rows);
 button(f,'Case JSON',()=>download('case.json',r),'caseJson');
 button(f,'Copy evidence',async()=>{try{await navigator.clipboard.writeText(r.evidence);note(main,'Copied')}catch{const t=el(main,'textarea',r.evidence);t.select()}},'copy');
 const p=el(main,'article');
 cards(p,{Requirement:r.expected,Verdict:r.status,Observation:r.actual});
 const a=svg(p,1080,146,'Availability and equality decision branches');
 labels.forEach((s,i)=>{
 const y=5+i*49,on=s===r.status;
 shape(a,'path',{d:'M200 72 L350 '+(y+18)+' H825',stroke:on?'#078176':'#d2dfeb','stroke-width':on?4:2,fill:'none'});
 node(a,350,y,300,['Available · equal','Available · different','Unavailable · skip comparison'][i],on);
 node(a,825,y,220,s,on)});
 node(a,5,54,200,'Observation available?',true);
 const pair=box(main,'split'),l=el(pair,'article'),b=el(pair,'article');
 el(l,'h2','Why this verdict?');badge(l,r.status);el(l,'p',r.evidence);
 el(l,'small','Only this fictional requirement is considered. Delivery and hardware are untested.');
 el(b,'h2',r.threat+' · '+r.title);el(b,'p',r.origin+' / '+(r.observation||'No valid reading'));
 el(b,'p',r.explanation);el(b,'small',r.ns?r.ns+' ns · native measurement':'Precomputed replay · timing excluded');
 button(l,'Trace requirement',()=>choose(key,2,pos));
}
function trace(rows){
 const f=box(main);picker(f,rows);
 button(f,'Zoom +',()=>{zoom+=.2;render()});button(f,'Zoom −',()=>{zoom=Math.max(.7,zoom-.2);render()});button(f,'Fit',()=>{zoom=1;render()});
 select(f,'traceFilter',{'':'All reviews',only:'Review only',...options(labels)},review,v=>{review=v;render()});
 button(f,'Trace JSON',()=>download('trace.json',{links:D.links,rows}));
 const p=el(main,'article');el(p,'h2','Requirements and evidence relationships');
 const paths=Object.values(D.links).flatMap(t=>t.cases.length?t.cases.map(k=>rows.find(r=>r.id===k)):[t]).filter(r=>!review||(review==='only'?!r.id:r.status===review));
 const w=box(p,'wrap'),a=svg(w,1140,38+paths.length*48,'Select a relationship for details');
 a.style.maxWidth='none';a.style.width=100*zoom+'%';
 const info=note(p,'Select a row to inspect. Grey rows without a case are untested.');
 ['Interface','Function','STRIDE review','Requirement','Observation','Verdict'].forEach((t,i)=>shape(a,'text',{x:8+i*190,y:21,fill:'#234766'},t));
 paths.forEach((r,j)=>{
 const g=shape(a,'g',{tabindex:0,role:'button','aria-label':r.threat+' '+(r.id||'review only')});
 const y=34+j*48,on=r.id===ids[pos]||!paths.some(x=>x.id===ids[pos])&&j===0;
 shape(g,'path',{d:'M12 '+(y+18)+' h1100',stroke:'#7b98ae','stroke-width':2});
 [r.interface,(r.function||'—')+' · '+r.mapping,r.threat+' · '+r.stride,r.id?r.id+' · '+r.expected:'Review only',r.actual||'—',r.status||'UNTESTED'].forEach((v,i)=>node(g,4+i*190,y,166,v,on));
 const show=()=>{info.textContent=r.threat+' · '+r.title+' • '+(r.source||'No source')+' • '+(r.origin||'Review only')+' • '+(r.observation||'No observation')};
 if(on)show();
 g.onclick=()=>{if(r.id){pos=ids.indexOf(r.id);render()}else show()};
 g.onkeydown=e=>{if(['Enter',' '].includes(e.key))g.onclick()};
 });
 el(p,'small','Teal = selected relationship. Function associations provide context only. No source execution.');
 const alt=el(p,'details');el(alt,'summary','Text alternative');paths.forEach(r=>el(alt,'p',[r.interface,r.mapping,r.source,r.threat,r.title,r.id,r.origin,r.status||'UNTESTED'].join(' · ')));
}
