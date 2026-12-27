"use strict";
const $=q=>document.querySelector(q), D=JSON.parse($('#payload').textContent);
const views=['Overview','Traceability','Mapping Inspector','Review Queue','Research Lab'];
const icons=['M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
'M3 9h6v6H3z M15 2h6v6h-6z M15 16h6v6h-6z M9 12h3V5h3 M12 12v7h3',
'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0 M15 15l6 6',
'M3 6l2 2 4-5 M12 6h9 M3 16l2 2 4-5 M12 16h9',
'M8 3h8 M10 3v7L3 21h18L14 10V3 M7 15h10'];
const methods=['Exact','Fuzzy','Greedy','Hungarian','Available','Evidence-aware','Equal'];
const fmt=x=>x==null?'N/A':Number(x).toFixed(4), pct=x=>x==null||x===''?'N/A':(100*x).toFixed(2)+'%';
const esc=x=>String(x??'—').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const options=(xs,current)=>xs.map(x=>'<option '+(x===current?'selected':'')+'>'+esc(x)+'</option>').join('');
const btn=(key,label,cls='')=>'<button class="'+cls+'" data-action="'+esc(key)+'">'+esc(label)+'</button>';
const badge=(v,c=v)=>'<span class="badge '+esc(c)+'">'+esc(v)+'</span>';
const bar=n=>'<div class="bar"><i style="width:'+Math.min(100,n*100)+'%"></i></div>';
const table=(heads,rows)=>'<div class="scroll"><table><thead><tr>'+heads.map(h=>'<th>'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
const stats=obj=>'<div class="stats">'+Object.entries(obj).map(([k,v])=>'<div class="card"><small>'+esc(k)+'</small><b>'+esc(v)+'</b></div>').join('')+'</div>';
const line=(s,cls='')=>'<div class="line '+cls+'">'+s+'</div>';
const panel=(title,s)=>'<article><h2>'+esc(title)+'</h2>'+s+'</article>';
const note=s=>'<div class="note">'+esc(s)+'</div>';
const select=(id,label,xs,current)=>'<label>'+esc(label)+' <select id="'+id+'">'+options(xs,current)+'</select></label>';
const title=s=>'<h1>'+esc(s)+'</h1>';
const dl=obj=>'<dl>'+Object.entries(obj).map(([k,v])=>'<dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd>').join('')+'</dl>';
function save(name,data,type){
 const link=document.createElement('a'); link.href=URL.createObjectURL(new Blob([data],{type}));
 link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000);
}
function csv(rows){
 const cell=v=>{let s=String(v??'');if(typeof v==='string'&&/^\s*[=+@-]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'};
 const keys=Object.keys(rows[0]);
 return [keys,...rows.map(r=>keys.map(k=>r[k]))].map(row=>row.map(cell).join(',')).join('\r\n');
}
let A,I,V,chosen,reveal,method,metric,preset,greedy,scene=-1,annotations={},history=[],filter,sort,query,focusOnly,collapsed,category,picked,box,timer,notice;
const names=D.examples.map(a=>a.group+' / '+a.key);
const prod=()=>A.presets.Production, fn=id=>A.functions[id]?.name??'Unmatched';
const assigned=()=>I.candidates.find(f=>f.selected);
const annotationKey=i=>A.key+'/'+i;
function choose(i){
 I=i;chosen=assigned()||I.candidates[0];picked='interface:'+I.id;reveal=false;box=null;notice='';
}
function setArch(a){
 A=a;choose(a.rows[0]);$('#arch').selectedIndex=D.examples.indexOf(a);
 preset='Production';metric='Algorithms';method='M4B/C';greedy=false;filter='All';query='';sort='Interface';
 focusOnly=false;collapsed=false;category='All nodes';
}
function go(v){V=v;render();window.scrollTo(0,0)}
function reset(){if(document.fullscreenElement)document.exitFullscreen();scene=-1;annotations={};history=[];setArch(D.examples[0]);go(0)}
function render(){
 clearInterval(timer);
 document.body.classList.toggle('show',scene>=0);
 $('#mode').textContent=V===4?'Experimental':'Production';
 $('#present').textContent=scene>=0?'Exit':'Present';
 $('nav').innerHTML=views.map((v,j)=>'<button data-action="view:'+j+'" class="'+(V===j?'active':'')+'"><svg width="17" height="17" style="vertical-align:middle" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="'+icons[j]+'"/></svg> '+v+'</button>').join('');
 $('#guide').innerHTML=scene<0?'':btn('prev','← Previous')+'<strong>'+esc((scene+1)+' / '+scenes.length+' · '+scenes[scene][1]())+'</strong>'+btn('next','Next →')+btn('full','Fullscreen')+btn('restart','Restart');
 $('main').innerHTML=[overview,graph,inspector,queue,lab][V]();
 if(V===1)bindGraph();
}
function benchmark(){
 const rows=D.comparison.filter(r=>r.dataset===method), r=rows[3];
 const held=method==='Held-out', data=held?D.held:D.scenarios;
 const labels=[...new Set(data.map(x=>x.architecture||x.scenario))];
 const heat=table([held?'Design':'Scenario',...methods.slice(0,4)],labels.map(k=>[esc(k),...data.filter(x=>(x.architecture||x.scenario)===k).slice(0,4).map(x=>'<div style="background:rgba(26,110,199,'+(.06+.88*x.accuracy)+');color:'+(x.accuracy>.59?'white':'#102a43')+';padding:3px 6px;border-radius:4px">'+Math.round(x.accuracy*100)+'%</div>')]));
 return line('<h2>Frozen studies · Hungarian production</h2>'+select('dataset','Dataset',['M4B/C','Held-out'],method)+badge(r.correct+' / '+r.N+' decisions'),'spread')+
 stats({'Decision accuracy':pct(r.accuracy),'Pair F1':pct(r.f1),'Automatic precision':pct(r.auto_precision),'Automatic coverage':pct(r.coverage)})+
 '<div class="grid">'+panel('Decision accuracy · '+r.N+' interfaces',table(['Method','Correct','Accuracy'],rows.slice(0,4).map((m,j)=>[methods[j],m.correct+'/'+r.N,pct(m.accuracy)+bar(m.accuracy)]))+
 note('Available-feature normalization: '+rows[4].correct+' correct versus '+r.correct+' in production. Incorrect automatic links: '+rows[4].wrong_auto+' versus '+r.wrong_auto+'.')+
 '<p>Codex-authored labels. Similarity does not establish intent or real-world accuracy.</p>')+panel('Decision accuracy by '+(held?'architecture':'scenario'),heat)+'</div>';
}
function overview(){
 const c=A.graph.counts, n=A.rows.length;
 return line('<div>'+title('Architecture overview')+'<p>Architecture-to-function mapping and defensive design traceability.</p></div>'+btn('view:1','Explore traceability →','primary'),'spread')+
 stats({'Components':c.component,'Interfaces':n,'Functions':c.function||0,'Matched':c.matched||0,'Review':c.review_mapping||0,'Unmatched':c.unmatched||0,'Cases':c.case||0,'Pending T4':c.pending})+
 line('<b>Mapping status</b><div class="bar" style="flex:1;height:11px">'+['matched','review_mapping','unmatched'].map((k,j)=>'<i style="background:'+['#0f766e','#cf820e','#c14242'][j]+';width:'+100*(c[k]||0)/n+'%"></i>').join('')+'</div>'+badge('Matched '+(c.matched||0),'matched')+badge('Review '+(c.review_mapping||0),'review')+badge('Unmatched '+(c.unmatched||0),'unmatched'))+benchmark();
}
function reference(i){
 if(!A.refs)return '<small>No reference labels for this fixture.</small>';
 const id=A.refs[i.id],correct=id===i.mapping.function_id;
 return btn('reveal',reveal?'Hide reference':'Reveal reference')+(reveal?' '+badge((correct?'Correct':'Incorrect')+' · '+fn(id),correct?'matched':'bad'):'');
}
function picker(){
 return '<select id="iface" aria-label="Interface">'+options(A.rows.map(i=>i.id+' · '+i.name),I.id+' · '+I.name)+'</select>';
}
function comparisonRows(i){
 return i.candidates.filter(f=>f.rank<=3||f.selected).map(f=>['#'+f.rank,btn('cand:'+f.id,f.name,chosen===f?'active':'')+'<small>'+esc(f.id+' · '+f.filename+':'+f.line)+'</small>',fmt(f.score),f.eligible?'Eligible':'Below 0.50',f.selected?badge('Global choice','matched'):f.owner?'Used by '+esc(f.owner):'Free',f.parts.map(p=>p.contribution.toFixed(3)).join(' / ')]);
}
function summary(rows){
 const count=s=>rows.filter(r=>r.status===s).length;
 return 'Σ '+fmt(rows.reduce((s,r)=>s+(r.score||0),0))+' · Auto '+pct(count('matched')/rows.length)+' · Review '+pct(count('review')/rows.length)+' · Unmatched '+count('unmatched')+(reveal&&A.refs?' · Correct '+rows.filter(r=>A.refs[r.interface]===r.function).length+'/'+rows.length:'');
}
function matrix(p,rows=p.rows){
 const ids=Object.keys(A.functions);
 return table(['Interface',...ids.map(f=>f+' · '+fn(f)),'Outcome'],rows.map(r=>[esc(r.interface),...ids.map(f=>{
 const v=p.matrix[r.interface][f];return r.function===f?badge('✓ '+fmt(v),'matched'):v<p.eligibility?badge('× '+fmt(v),'bad'):badge(fmt(v),'');
 }),badge(r.status)]))+'<small>✓ Selected · × Ineligible · Blue = eligible alternative. One function can serve only one interface.</small>';
}
function inspector(){
 const f=chosen, m=I.mapping, g=assigned();
 const assignments=table(['Interface','Greedy','Hungarian'],prod().rows.map((r,j)=>[esc(r.interface),esc(fn(A.greedy[j].function)),esc(fn(r.function))+(r.function===A.greedy[j].function?'':badge('Different','review'))]));
 const details=f?line('<b>'+esc(f.name)+'</b>'+badge(f.selected?'Global choice':'Candidate only')+'<span>'+esc(f.filename+':'+f.line)+'</span>')+
 table(['Feature','Architecture','Function','Evidence','Similarity','Weight','Contribution'],f.parts.map(p=>[esc(p.feature),esc(p.left),esc(p.right),badge(p.state,p.state==='agreement'?'matched':'review'),fmt(p.similarity),p.weight.toFixed(2),fmt(p.contribution)+bar(p.contribution)]))+
 note(f.parts.map(p=>p.weight.toFixed(2)+' × '+fmt(p.similarity)).join(' + ')+' ≈ '+fmt(f.score)+' · Full precision before rounding')+
 '<details><summary>Normalized comparisons & evidence</summary>'+f.parts.map(p=>'<p>'+esc(p.explanation+' · '+JSON.stringify(p.normalized))+'</p>').join('')+'</details>':'No functions available.';
 return line(title('Mapping inspector')+picker()+reference(I))+
 '<div class="grid split">'+panel(I.name+' → '+fn(m.function_id),'<small>'+esc(I.normalized+' → '+(g?.parts[0].normalized[1]??'—'))+'</small>'+details)+
 panel('Production decision',badge(m.status)+'<b class="score">'+fmt(m.score)+'</b><small>Similarity · not a probability</small>'+bar(m.score||0)+
 dl({'Inspected evidence':f?pct(f.mass)+' · '+f.count+'/4':'N/A','Local margin':fmt(I.margin)+' · '+(I.band||'N/A'),'Selected rank':I.rank??'N/A','Local loss':fmt(I.delta),'Eligible / tied / nearby':[I.eligible,I.ties,I.near].join(' / '),'Contested':I.contested??'N/A','Objective gap':fmt(I.gap)})+
 '<p>'+esc(I.explanation)+'</p>'+(reveal&&A.refs&&A.refs[I.id]!==m.function_id?note('The intended identity differs. The name and metadata may omit context such as left versus right.'):'')+'<small>Heuristic bands at 0.05 and 0.15. Even complete evidence may omit distinguishing context.</small>')+'</div>'+
 panel('Local ranking · highest three plus global choice',table(['Rank','Candidate','Similarity','Eligibility','Assignment','Name / protocol / type / fields'],comparisonRows(I))+
 '<p>Rank 1 is local. Hungarian maximizes total eligible similarity across all rows.</p>')+
 '<details '+(greedy?'open':'')+'><summary>Technical details · assignment matrix</summary>'+btn('greedy',greedy?'Show Hungarian':'Compare greedy')+
 '<p>Hungarian '+summary(prod().rows)+'</p><p>Greedy '+summary(A.greedy)+'</p>'+assignments+matrix(prod(),greedy?A.greedy:prod().rows)+'</details>';
}

const node=k=>A.graph.nodes.find(n=>n.key===k);
function detail(){
 const n=node(picked),g=assigned();
 const data={
 component:{Name:n.label},
 interface:{Source:node('component:'+I.source_id).label,Target:node('component:'+I.target_id).label,Protocol:I.protocol,Type:I.data_type,Fields:I.fields,Status:I.mapping.status,Function:g?.name,Similarity:fmt(g?.score),Evidence:pct(g?.mass)},
 function:{File:n.filename,Line:n.line,Type:n.data_type,Parameters:n.fields,'Protocol hint':n.protocol},
 review:{STRIDE:n.stride,Likelihood:n.likelihood,Impact:n.impact,Risk:n.risk,Severity:n.severity,Control:n.control,Scope:n.review_only?'Review only':'Case linked'},
 control:{Review:n.parent,Recommendation:n.control},case:{Review:n.parent,Kind:n.case_kind,Expected:n.expected,Status:n.status}
 };
 return badge(n.key)+'<h2>'+esc(n.label)+'</h2>'+dl(data[n.kind])+line(btn('trace','Trace this interface','primary')+btn('skip','Skip')+btn('view:2','Inspect mapping'))+'<small>Reviews attach to interfaces. Cases are pending T4 validation.</small>';
}
function graph(){
 return line(title('Design traceability')+picker()+btn('svg','Export SVG'),'spread')+
 '<div class="grid split"><article>'+line('<input id="find" placeholder="Find name or ID" aria-label="Graph search">'+select('category','',['All nodes','component','interface','function','review','control','case'],category)+btn('focus',focusOnly?'Complete architecture':'Selected only')+btn('collapse',collapsed?'Expand reviews':'Collapse reviews')+btn('in','＋')+btn('out','−')+btn('fit','Fit')+btn('resetgraph','Reset graph'),'toolbar')+
 A.svg+line(['Component','Interface','Function','Review','Control','Case · pending'].map((k,j)=>'<b style="font-size:.88em;color:'+['#455d7b','#2059ce','#0f766e','#864baf','#12677c','#94520b'][j]+'">'+k+'</b>').join(''))+
 '<small>Arrows show design relationships. Drag to pan · wheel to zoom · select a node for details.</small></article><article id="detail">'+detail()+'</article></div>';
}
function paint(stage=9){
 const related=A.graph.traces[I.id],visible=new Set(),term=$('#find').value.trim().toLowerCase();
 document.querySelectorAll('#canvas g').forEach(el=>{
 const k=el.dataset.key,n=node(k),on=related.includes(k),level=['component','interface','function','review','control','case'].indexOf(n.kind);
 const hide=(focusOnly&&!on)||(collapsed&&level>=4)||(category!=='All nodes'&&category!==n.kind);
 el.style.display=hide?'none':'';
 if(!hide)visible.add(k);
 el.classList.toggle('picked',picked===k);
 el.classList.toggle('dim',term?!((k+' '+n.label).toLowerCase().includes(term)):(level>stage||(!on&&k!==picked&&category==='All nodes'&&!collapsed)));
 });
 document.querySelectorAll('#canvas [data-from]').forEach(el=>{
 const keys=[el.dataset.from,el.dataset.to];
 el.style.display=keys.every(k=>visible.has(k))?'':'none';
 el.classList.toggle('dim',!keys.every(k=>related.includes(k))||stage<['component','interface','function','review','control','case'].indexOf(node(keys[1]).kind));
 });
}
function zoom(f){
 const [x,y,w,h]=box;if(w*f<140||w*f>3600)return;
 box=[x+w*(1-f)/2,y+h*(1-f)/2,w*f,h*f];$('#canvas').setAttribute('viewBox',box.join(' '));
}
function bindGraph(){
 const svg=$('#canvas');
 box=box||svg.getAttribute('viewBox').split(' ').map(Number);zoom(1);paint();
 $('#find').oninput=()=>paint();
 function pick(k){
 const next=A.rows.find(i=>A.graph.traces[i.id].includes(k));
 if(next&&!A.graph.traces[I.id].includes(k)){const old=box;choose(next);box=old}
 picked=k;$('#iface').selectedIndex=A.rows.indexOf(I);$('#detail').innerHTML=detail();paint();
 }
 svg.querySelectorAll('g').forEach(g=>{
 g.onclick=()=>pick(g.dataset.key);
 g.onkeydown=e=>{if(e.key==='Enter')pick(g.dataset.key)};
 });
 svg.querySelectorAll('[data-to]').forEach(p=>p.onclick=()=>pick(p.dataset.to));
 svg.onwheel=e=>{e.preventDefault();zoom(e.deltaY>0?1.15:.87)};
 let start;
 svg.onpointerdown=e=>{if(e.target.closest('g'))return;start=[e.clientX,e.clientY,...box];svg.setPointerCapture(e.pointerId)};
 svg.onpointermove=e=>{if(!start)return;const scale=svg.getScreenCTM().a;
 box[0]=start[2]+(start[0]-e.clientX)/scale;box[1]=start[3]+(start[1]-e.clientY)/scale;zoom(1)};
 svg.onpointerup=svg.onpointercancel=()=>start=null;
}
function flags(i){
 const f=i.candidates.find(x=>x.selected)||i.candidates[0];
 return Object.entries({'Missing metadata':f?.count<4,'Small margin':i.band==='Small','Tied':i.ties>1,'Global rank > 1':i.rank>1,'Contested':i.contested,'No eligible':!i.eligible,'Limited evidence':!f||f.count<=2}).filter(x=>x[1]).map(x=>x[0]);
}
function queue(){
 const reasons=['All','Missing metadata','Small margin','Tied','Global rank > 1','Contested','No eligible','Limited evidence'];
 const data=A.rows.filter(i=>filter==='All'||flags(i).includes(filter)).filter(i=>(i.id+' '+i.name+' '+fn(i.mapping.function_id)).toLowerCase().includes(query.toLowerCase()));
 data.sort((a,b)=>sort==='Interface'?a.id.localeCompare(b.id):(a.margin??2)-(b.margin??2));
 const lists=['review','unmatched','matched'].map((s,j)=>{
 const rows=data.filter(i=>i.mapping.status===s&&(j!==2||flags(i).length));
 return '<h2>'+['Provisional mappings','Unmatched interfaces','Additional diagnostics · matched'][j]+' ('+rows.length+')</h2>'+(rows.length?table(['Interface','Production','Indicators','Annotation'],rows.map(i=>[btn('row:'+i.id,i.id+' · '+i.name,i===I?'active':''),badge(i.mapping.status)+' '+esc(fn(i.mapping.function_id)),esc(flags(i).join(', ')),esc(annotations[annotationKey(i.id)]?.action)])):'<p>No items in this group.</p>');
 }).join('');
 return title('Review queue')+line('<input id="search" placeholder="Search by ID or name" value="'+esc(query)+'">'+select('filter','Filter',reasons,filter)+select('sort','Sort',['Interface','Margin'],sort)+btn('undo','Undo')+btn('clear','Clear')+btn('annotations','Export JSON'))+
 '<div class="grid">'+panel('Production status & research flags',lists)+panel(I.id+' · '+I.name,
 line(picker()+btn('view:1','Graph')+btn('view:2','Mapping inspector'))+reference(I)+
 table(['Candidate','Score','Owner'],I.candidates.map(f=>[btn('cand:'+f.id,f.name,f===chosen?'active':''),fmt(f.score),esc(f.owner)]))+
 line(btn('accept','Accept suggestion')+btn('keep','Keep for review')+btn('reject','Reject')+btn('alternative','Select alternative'))+
 note(notice||'In-memory annotations only. Production assignments stay unchanged. Acceptance does not verify correctness.')+
 dl({'Selected candidate':chosen?.name,'Local annotation':annotations[annotationKey(I.id)]?.action,'Local choice':annotations[annotationKey(I.id)]?.function}))+'</div>';
}
function annotate(action){
 const key=annotationKey(I.id),f=action==='alternative'?chosen:['accept','keep'].includes(action)?assigned():null;
 if(['accept','alternative'].includes(action)&&(!f||(action==='alternative'&&f.selected)))return notice='Choose a valid alternative or an existing suggestion.';
 if(f){
 for(const i of A.rows){
 const other=annotations[annotationKey(i.id)];
 const used=other?other.function:i.mapping.function_id;
 if(i!==I&&used===f.id)return notice='Conflict: '+i.id+' already holds '+f.name+'. Release it with Reject first.';
 }
 }
 history.push({...annotations});annotations[key]={action,function:f?.id??(action==='keep'?I.mapping.function_id:null)};
 notice='Saved locally · '+action;
}

function plot(){
 const c=D.charts[metric],data=c.rows,unit=['pipeline','count','omitted_gap_pp'].includes(c.y)?1:100;
 const max=unit===100?100:Math.max(1,...data.map(r=>Math.abs(+r[c.y])));
 const label=r=>metric==='Missing metadata'?r.scope+' '+r.strategy:metric==='Precision vs coverage'?pct(r.coverage)+' @ '+r.threshold:r[c.x];
 return '<p>'+esc(c.x)+' → '+esc(c.y)+(unit===100?' (%)':c.y==='pipeline'?' (ms)':'')+' · scale 0 – '+max.toFixed(2)+'</p>'+
 '<svg class="chart" viewBox="0 0 570 '+(data.length*29+8)+'">'+data.map((r,j)=>{
 const v=+r[c.y]*unit;
 return '<g transform="translate(0 '+(j*29+3)+')"><title>'+esc(label(r)+' · '+c.y+' '+v.toFixed(2))+'</title><text x="0" y="17" fill="#294563">'+esc(label(r))+'</text><rect x="166" y="2" width="326" height="19" rx="4" fill="#eaf0f6"/><rect x="166" y="2" width="'+(326*v/max)+'" height="19" rx="4" fill="'+(j%2?'#0f766e':'#285fc9')+'"/><text x="500" y="17" fill="#102a43">'+v.toFixed(2)+'</text></g>';
 }).join('')+'</svg>';
}
function lab(){
 const p=A.presets[preset],rows=p.rows,base=prod().rows,changed=rows.filter((r,j)=>r.function!==base[j].function);
 const h=D.hardware;
 return line(title('Research lab')+badge('Experimental · selected design only','review')+reference(I))+
 '<div class="grid">'+panel('Exact Python experiments',line(select('preset','Preset',Object.keys(A.presets),preset)+btn('restore','Restore production configuration'))+
 '<p>Normalized name / protocol / type / fields</p>'+line(p.weights.map(w=>badge(pct(w))).join('')+badge(p.strategy))+
 '<p>Eligibility '+p.eligibility+' · Automatic '+p.auto+' · '+changed.length+' changed associations</p>'+
 table(['Interface','Production','Experiment','Status'],rows.map((r,j)=>[esc(r.interface),esc(fn(base[j].function)),esc(fn(r.function))+(r.function!==base[j].function?' *':''),badge(r.status)]))+
 '<p>Production '+summary(base)+'</p><p>Experiment '+summary(rows)+'</p><small>Precomputed presets only. M0 fixed · M1 available · M2 single-feature review.</small>'+
 '<details open><summary>Experimental similarity matrix</summary>'+matrix(p)+'</details>')+
 panel('Measured results · '+(metric==='Scalability'?'performance workloads':'M4B/C'),line(select('metric','Series',Object.keys(D.charts),metric)+btn('csv','Export series CSV'))+plot()+
 (metric==='Scalability'?note(h.cpu+' · '+h.installed_GiB+' GiB · '+h.os+'. Recorded medians after two warmups. Repetitions by size: '+D.charts.Scalability.rows.map(r=>r.interfaces+'/'+r.candidates+': '+r.repetitions).join(', ')+'. Independent of dashboard timing.'):'<small>Frozen synthetic examples · '+esc(D.run)+'</small>')+
 '<details><summary>Series key</summary><p>A1–A4: exact, fuzzy, greedy, Hungarian. E0–E8: production, omit name, protocol, type, fields, name only, equal, name + protocol, repeat no fields. W0–W7: production, equal, name, protocol, type, fields, name + protocol, metadata. Stability shows the accuracy gap after omitting each architecture.</p></details>')+'</div>'+
 panel('Seven methods · '+method,line(select('dataset','Dataset',['M4B/C','Held-out'],method)+btn('methods','Export dataset CSV'))+
 table(['Method','Correct','Accuracy','F1','Auto precision','Coverage','Auto errors'],D.comparison.filter(r=>r.dataset===method).map((r,j)=>[r.method+' · '+methods[j],r.correct+'/'+r.N,pct(r.accuracy),pct(r.f1),pct(r.auto_precision),pct(r.coverage),r.wrong_auto])));
}
const fixture=D.examples[0],different=D.examples.find(a=>a.greedy.some((r,j)=>r.function!==a.presets.Production.rows[j].function));
const errorCase=D.examples.find(a=>a.key==='D5-Lighting');
const sparse=D.examples.find(a=>a.key.startsWith('D4')&&a.presets.Production.rows.some((r,j)=>r.function!==a.presets['Available features'].rows[j].function));
const scenes=[
 [0,()=>A.rows.length+' interfaces · '+A.graph.counts.case+' case specifications, pending T4.'],
 [1,()=>I.name+' maps to '+fn(I.mapping.function_id)+'. Select a node.'],
 [2,()=>assigned().count+' features contribute to '+fmt(I.mapping.score)+' similarity.'],
 [2,()=>A.key+' · Compare one-to-one choices in the matrix below.'],
 [2,()=>I.id+' · '+fmt(I.mapping.score)+' similarity, but the reference differs.'],
 [4,()=>A.key+' · Compare fixed and available metadata.'],
 [1,()=>I.name+' · Trace design reviews, controls and pending cases.'],
 [0,()=> 'Held-out study · '+D.comparison.find(r=>r.method==='H0'&&r.dataset==='Held-out').correct+' correct production decisions.'],
 [4,()=> 'Recorded synthetic workloads · '+D.charts.Scalability.rows.at(-1).interfaces+' interfaces at largest size.']
];
function show(j){
 scene=Math.max(0,Math.min(scenes.length-1,j));
 setArch([fixture,fixture,fixture,different,errorCase,sparse,fixture,D.examples.at(-1),fixture][scene]);
 if(scene===3){choose(A.rows.find(i=>A.greedy.find(r=>r.interface===i.id).function!==i.mapping.function_id));greedy=true;reveal=true}
 if(scene===4){choose(A.rows.find(i=>i.id==='U197'));reveal=true}
 if(scene===5){preset='Available features';reveal=true}
 if(scene>=7)method='Held-out';
 if(scene===8)metric='Scalability';
 go(scenes[scene][0]);
 if(scene===3)$('main>details').scrollIntoView({block:'start'});
 if(scene===6)trace();
}
function trace(){
 clearInterval(timer);let j=0;paint(j);
 if(matchMedia('(prefers-reduced-motion: reduce)').matches)return paint();
 timer=setInterval(()=>{paint(++j);if(j>=5)clearInterval(timer)},520);
}
$('#arch').innerHTML=options(names,names[0]);
document.onchange=e=>{
 const {id,value,selectedIndex:j}=e.target;
 if(id==='arch'){scene=-1;setArch(D.examples[j])}
 else if(id==='iface')choose(A.rows[j]);
 else if(id==='dataset')method=value;
 else if(id==='preset')preset=value;
 else if(id==='metric')metric=value;
 else if(id==='category')category=value;
 else if(id==='sort')sort=value;
 else if(id==='filter')filter=value;
 else return;
 render();
};
document.oninput=e=>{
 if(e.target.id==='search'){query=e.target.value;const pos=e.target.selectionStart;render();$('#search').focus();$('#search').setSelectionRange(pos,pos)}
};
document.onclick=e=>{
 const b=e.target.closest('button');if(!b)return;
 const [k,id]=(b.dataset.action||b.id).split(':');
 switch(k){
 case 'reset':return reset();
 case 'present':if(scene<0)return show(0);scene=-1;if(document.fullscreenElement)document.exitFullscreen();break;
 case 'prev':return show(scene-1);
 case 'next':return show(scene+1);
 case 'restart':return show(0);
 case 'full':return document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen?.().catch(()=>{});
 case 'view':return go(+id);
 case 'reveal':reveal=!reveal;break;
 case 'row':choose(A.rows.find(i=>i.id===id));break;
 case 'cand':chosen=I.candidates.find(f=>f.id===id);break;
 case 'greedy':greedy=!greedy;break;
 case 'restore':preset='Production';break;
 case 'focus':focusOnly=!focusOnly;category='All nodes';break;
 case 'collapse':collapsed=!collapsed;break;
 case 'fit':box=null;break;
 case 'resetgraph':box=null;focusOnly=collapsed=false;category='All nodes';picked='interface:'+I.id;break;
 case 'in':return zoom(.8);
 case 'out':return zoom(1.25);
 case 'trace':focusOnly=true;collapsed=false;category='All nodes';render();return trace();
 case 'skip':clearInterval(timer);return paint();
 case 'svg':{
 const copy=$('#canvas').cloneNode(true);
 copy.querySelectorAll('.dim').forEach(el=>el.setAttribute('opacity','.22'));
 return save('trace.svg',new XMLSerializer().serializeToString(copy),'image/svg+xml')}
 case 'annotations':return save('review.json',JSON.stringify(annotations,null,2),'application/json');
 case 'undo':annotations=history.pop()||annotations;notice='';break;
 case 'clear':history.push({...annotations});annotations={};notice='';break;
 case 'csv':return save(metric+'.csv',csv(D.charts[metric].rows),'text/csv');
 case 'methods':return save('methods.csv',csv(D.comparison.filter(r=>r.dataset===method)),'text/csv');
 default:annotate(k);
 }
 render();
};
document.onkeydown=e=>{
 if(['INPUT','SELECT'].includes(e.target.tagName))return;
 if(scene>=0){
 if(e.key==='ArrowRight')show(scene+1);
 if(e.key==='ArrowLeft')show(scene-1);
 if(e.key==='Escape')$('#present').click();
 }else if(/^[1-5]$/.test(e.key))go(+e.key-1);
};
reset();
