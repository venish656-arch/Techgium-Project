'use strict';
const $=id=>document.getElementById(id), D=JSON.parse($('records').textContent), M=$('main'), S=D.summary;
const pages=['Pipeline Explorer','Contract Inspector','Traceability Journey','Robustness Lab','Performance Observatory'];
let sid='S00',view=0,stage=0,timer=null,scene=-1,object='Plan',cid='',iface='',filter='',zoom=1,mr=1,size=6;
const run=()=>D.runs[sid], input=()=>D.inputs[sid], plan=()=>run().plan, results=()=>D.measured[sid];
const opts=items=>Object.fromEntries(items.map(t=>[t,t]));
function el(p,t,v='',cls=''){
 const n=document.createElement(t);n.className=cls;n.textContent=v;p.append(n);return n;
}
const box=(p,c='row')=>el(p,'div','',c), note=(p,t)=>el(p,'div',t,'note');
function btn(p,t,fn,id='',cls=''){
 const b=el(p,'button',t,cls);b.id=id;b.onclick=fn;return b
}
function pick(p,id,items,v,fn,title=id){
 const n=el(p,'select');n.id=id;n.setAttribute('aria-label',title);
 for(const [k,t] of Object.entries(items))n.add(new Option(t,k));
 n.value=v;n.onchange=()=>fn(n.value);return n
}
function cards(p,obj){
 const g=box(p,'grid');
 for(const [k,v] of Object.entries(obj)){const n=el(g,'div',k,'stat');el(n,'b',v).dataset.metric=k}
}
function table(p,heads,rows,id='',highlight=()=>false){
 const t=el(box(p,'wrap'),'table');t.id=id;
 const h=el(el(t,'thead'),'tr');heads.forEach(x=>el(h,'th',x));
 const body=el(t,'tbody');
 rows.forEach((r,i)=>{const tr=el(body,'tr','',highlight(i)?'selected':'');
 r.forEach(x=>{const cell=el(tr,'td');if(typeof x==='function')x(cell);else cell.textContent=x??'—'})});
 return t
}
const badge=(p,s)=>el(p,'span',s,'tag '+s), pretty=x=>JSON.stringify(x,null,2);
function download(name,value){
 const link=document.createElement('a');link.download=name;
 const quote=v=>{let s=String(v??'');if(/^\s*[=+@-]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'};
 const text=name.endsWith('.csv')?[Object.keys(value[0]),...value.map(r=>Object.values(r))].map(r=>r.map(quote).join(',')).join('\r\n'):pretty(value);
 link.href=URL.createObjectURL(new Blob([text]));link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
}
function shape(p,t,attrs,label=''){
 const n=document.createElementNS('http://www.w3.org/2000/svg',t);
 for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);n.textContent=label;p.append(n);return n
}
const svg=(p,w,h,label)=>shape(p,'svg',{viewBox:'0 0 '+w+' '+h,role:'img','aria-label':label});
function stop(){clearInterval(timer);timer=null}
function choose(k,v=view){stop();sid=k;view=v;cid=plan().cases[0]?.id||'';iface=filter='';zoom=1;stage=0;render()}
function reset(){scene=-1;$('guide').hidden=true;mr=1;size=6;object='Plan';choose('S00',0)}
function render(){
 const focus=document.activeElement.id;
 for(const n of [M,$('tools'),$('nav')])n.replaceChildren();
 $('mode').textContent='T3 '+S.modes.T3+'   •   T4 '+S.modes.T4;
 pages.forEach((t,i)=>btn($('nav'),t,()=>{stop();view=i;render()},'tab'+i,i===view?'active':''));
 const f=$('tools');
 pick(f,'scenario',Object.fromEntries(Object.keys(D.runs).map(k=>[k,k+' · '+D.inputs[k].name])),sid,k=>choose(k));
 badge(f,run().contract?'Contract verified':'Check failed');
 btn(f,'Reset',reset,'reset');btn(f,'Export evidence',()=>download(sid+'.json',{input:input(),plan:plan(),results:results()}),'export');
 btn(f,'Present',()=>tour(0),'present','primary');
 el(M,'h1',pages[view]);
 [pipeline,contracts,trace,robust,performanceView][view]();
 if(focus)$(focus)?.focus({preventScroll:true})
}
function stages(){
 const a=input().architecture,s=input().sources,p=plan(),r=results().results;
 return [
 ['Architecture','Validate fictional interfaces',a.components,a.interfaces,'Architecture.model_validate','Topology supplied by the scenario.'],
 ['Source text','Read inert files',s,s.map(x=>x.text),'Source.model_validate','No compilation or execution.'],
 ['Functions','Extract declarations',s,p.functions,'Tree-sitter via T3','Supported definitions only.'],
 ['Associations','Assign interfaces',a.interfaces,p.mappings,'T3 weighted assignment','Similarity is contextual.'],
 ['STRIDE review','Generate review items',p.mappings,p.threats,'T3 design rules','A prompt is not a vulnerability finding.'],
 ['Shared Plan','Link requirements',p.threats,p.cases,'check_plan','Review-only items have no case.'],
 ['Public T4','Compare M6 observations',p.cases,r,'validate → M7','Fictional observations only.'],
 ['Shared Results','Verify case identities',p.cases,r,'check_results','Contract checks cannot establish field safety.']]
}
function jump(i){stage=i;render()}
function pipeline(){
 const c=run().counts,all=stages();
 cards(M,{Interfaces:input().architecture.interfaces.length,Functions:c.functions,Mappings:c.mappings,Reviews:c.reviews,Cases:c.planned,Results:c.returned,'Review only':c.reviews-c.tested});
 const f=box(M);btn(f,'▶ Replay pipeline',()=>{stop();jump(0);timer=setInterval(()=>{if(stage>=7)stop();else jump(stage+1)},1700)},'play','primary');
 btn(f,'Pause',stop,'pause');btn(f,'Previous',()=>{stop();jump(Math.max(stage-1,0))},'prev');
 btn(f,'Next',()=>{stop();jump(Math.min(stage+1,7))},'next');
 btn(f,'Restart',()=>{stop();jump(0)},'restart');btn(f,'Show complete',()=>{stop();jump(8)},'complete');
 el(f,'small','Evidence replay • presentation pace is independent of measured time');
 const g=box(M,'stages');
 all.forEach(([t,desc,a,b],j)=>{
 const n=btn(g,'',()=>{stop();jump(j)},'stage'+j,stage===j||stage===8?'active':'');
 el(n,'small','0'+(j+1)+'   /   '+(run().contract?'✓ verified':'incomplete'));
 el(n,'b',t);el(n,'div',desc);el(n,'small',a.length+' in  →  '+b.length+' out');
 shape(svg(n,32,22,'Sequence'),'path',{d:'M1 11H28 M19 3L28 11 19 19',fill:'none',stroke:stage===j?'#71f0d8':'#67aabd','stroke-width':2.5});
 });
 const p=el(M,'article');
 if(stage===8){table(p,['Stage','Method','Inputs','Outputs'],all.map(x=>[x[0],x[4],x[2].length,x[3].length]));return}
 const [t,desc,a,b,method,limit]=all[stage];
 el(p,'h2',t+'   /   '+method);el(p,'p',desc+' • '+limit+' Shared Plan and Results checked.');
 const cols=box(p,'split');
 for(const [k,v] of [['Input',a],['Computed record',b]]){
 const cell=box(cols,'');el(cell,'small',k);const pre=el(cell,'pre',pretty(v));pre.style.maxHeight='148px'}
}
function contracts(){
 const p=plan(),r=results(),objects={Architecture:input().architecture,Source:input().sources,Plan:p,Results:r};
 const f=box(M);pick(f,'object',opts(Object.keys(objects)),object,k=>{object=k;render()});
 const data=objects[object],text=pretty(data);
 const q=el(f,'input');q.placeholder='Search JSON';q.id='search';
 btn(f,'Download JSON',()=>download(object+'.json',data),'json');
 btn(f,'Copy',async()=>{try{await navigator.clipboard.writeText(text)}catch{const n=el(M,'textarea',text);n.select()}});
 el(f,'strong',(data.version?'v'+data.version:'Source list')+' • '+r.results.length+'/'+p.cases.length+' results linked');
 note(M,'T1 sends Architecture and Source records to analyze(architecture: Architecture, sources: list[Source]) → Plan. T1 passes this Plan to validate(plan: Plan) → Results.');
 const d=el(M,'details');el(d,'summary','Expand '+object+' JSON');const pre=el(d,'pre',text);pre.id='jsonText';
 q.oninput=()=>{d.open=true;pre.textContent=text.split('\n').filter(l=>l.toLowerCase().includes(q.value.toLowerCase())).join('\n')||'No matches'};
 const pair=box(M,'split');
 for(const [name,items,left] of [['T3 · Plan cases',p.cases,true],['T4 · Results',r.results,false]]){
 const a=el(pair,'article');el(a,'h2',name);
 if(!items.length)el(a,'p','Untested • no planned cases');
 table(a,left?['ID','Review','Policy','Expected']:['ID','Observed','Verdict','ms'],items.map(x=>{
 const k=x.id||x.case_id;
 return [c=>btn(c,k,()=>{cid=k;render()}),...(left?[x.threat_id,x.kind,x.expected]:[x.actual,c=>badge(c,x.status),x.duration_ms])]}),left?'left':'right',j=>(items[j].id||items[j].case_id)===cid)
 }
 if(cid)note(M,run().results[cid].evidence);
}
function trace(){
 const a=input().architecture,p=plan(),f=box(M);
 pick(f,'interface',{'':'All interfaces',...optionsOf(a.interfaces)},iface,k=>{iface=k;cid='';render()});
 pick(f,'verdict',{'':'All verdicts',...opts(['PASS','FAIL','ERROR','Review only'])},filter,k=>{filter=k;cid='';render()});
 const paths=D.traces[sid].filter(x=>(!iface||x.interface===iface)&&(!filter||(x.result?.status||'Review only')===filter));
 const index=Math.max(0,paths.findIndex(x=>(x.id||x.threat)===cid));
 if(paths.length)pick(f,'case',Object.fromEntries(paths.map((x,i)=>[i,x.id||x.threat+' · untested'])),index,k=>{cid=paths[k].id||paths[k].threat;render()});
 for(const [t,v] of [['Zoom +',.2],['Zoom −',-.2],['Fit',0]])btn(f,t,()=>{zoom=v?Math.max(.7,zoom+v):1;render()});
 const x=paths[index],mapping=p.mappings.find(m=>m.interface_id===(x?.interface||iface));
 if(!x){note(M,'No review relationships match. '+(mapping?.status||''));return}
 const fn=p.functions.find(y=>y.id===mapping.function_id);
 const graph=el(M,'article'),w=box(graph,'wrap'),g=svg(w,1150,108,'Selected requirement chain');
 g.style.width=100*zoom+'%';g.style.maxWidth='none';
 shape(g,'path',{d:'M55 60H1060',stroke:'#149889','stroke-width':3});
 const values=[x.interface,fn?.id||'Unavailable',x.threat,x.id||'Review only',x.result?.actual||'—',x.result?.status||'UNTESTED'];
 ['Interface','Association','STRIDE','Case','Observation','Verdict'].forEach((t,j)=>{
 const left=4+j*193;
 shape(g,'text',{x:left+84,y:19,'text-anchor':'middle',fill:'#415c72'},t);
 shape(g,'rect',{x:left,y:34,width:168,height:51,rx:7,fill:j===5?'#076963':'#133855'});
 shape(g,'text',{x:left+84,y:65,'text-anchor':'middle',fill:'white'},values[j])});
 const pair=box(M,'split'),l=el(pair,'article'),b=el(pair,'article');
 el(l,'h2','Design context · '+x.interface);el(l,'p',x.mapping+' • '+(fn?fn.name+' / '+x.source+' / score '+mapping.score:'No source association'));
 el(l,'p','STRIDE '+x.stride+' · '+x.title+' · risk '+x.risk+' / 25');
 el(l,'small','Contextual source association only. No function was executed.');
 el(b,'h2',x.id?'Required '+x.expected:'Review only');el(b,'p',x.result?.evidence||'Untested. No linked requirement.');
 if(x.supplementary)el(b,'p','Verified M6 context • '+x.supplementary.observation+' • '+x.supplementary.origin);
 el(b,'small','PASS = agreement • FAIL = difference • ERROR = unavailable');
 table(graph,['Interface','Function','Review','Case','Expected','Actual','Verdict'],paths.map((t,i)=>[t.interface,t.function||'Unavailable',t.threat,c=>btn(c,t.id||'Review only',()=>{cid=t.id||t.threat;render()}),t.expected,t.result?.actual,t.result?.status||'UNTESTED']),'chain',j=>j===index)
}
function optionsOf(rows){return Object.fromEntries(rows.map(r=>[r.id,r.id+' · '+r.name]))}
