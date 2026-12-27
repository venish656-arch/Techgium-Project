'use strict';
const $=id=>document.getElementById(id);
const D=JSON.parse($('data').textContent), defs=D.definitions;
const views=['overview','inspector','comparison','coverage'];
const icons=[
 'M12 2L3 6V12Q4 18 12 22Q20 18 21 12V6ZM8 12L11 15L16 9',
 'M2 7H22V17H2ZM6 7V12M10 7V10M14 7V12M18 7V10',
 'M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M12 6V12L16 15',
 'M5 10H19V21H5ZM8 10V7A4 4 0 1 1 16 7V10M12 14V17',
 'M5 2H14L20 8V22H5ZM14 2V8H20M8 14L11 17L16 12',
 'M3 5V19M21 5V19M3 12H21M8 8L4 12L8 16M16 8L20 12L16 16'
];
let key=D.named[0],chosen=0,view=0,page='summary',scene=-1,flash=-1;
const current=()=>D.states[key];
const text=(id,t)=>$(id).textContent=t;
function el(tag,parent,label,cls){
 const n=document.createElement(tag);
 if(label!=null)n.textContent=label;
 if(cls)n.className=cls;
 parent.append(n);
 return n;
}
function svg(tag,parent,attrs,label){
 const n=document.createElementNS('http://www.w3.org/2000/svg',tag);
 for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);
 if(label!=null)n.textContent=label;
 parent.append(n);return n;
}
function options(id,rows){
 $(id).replaceChildren();
 for(const [v,label] of rows)$(id).add(new Option(label,v));
}
function badge(result){
 const n=document.createElement('span');n.className='badge '+result;n.textContent=result;return n;
}
function stats(id,obj){
 $(id).replaceChildren();
 for(const [name,v] of Object.entries(obj)){
  const card=el('div',$(id),null,'stat');el('small',card,name);el('b',card,v);
 }
}
function table(id,columns,rows,highlight=()=>false){
 $(id).replaceChildren();
 const node=el('table',$(id)),head=el('tr',el('thead',node)),body=el('tbody',node);
 columns.forEach(k=>el('th',head,k));
 rows.forEach((cells,j)=>{
  const tr=el('tr',body,null,highlight(j)?'selected':'');
  for(const value of cells){
   const td=el('td',tr);
   if(value instanceof Node)td.append(value);else td.textContent=value;
  }
 });
 return body;
}
function toggle(parent,j){
 const o=current().observations[j],id='toggle'+j;
 const b=el('button',parent,o.state?'True':'False','switch');
 b.id=id;b.setAttribute('role','switch');b.setAttribute('aria-checked',String(o.state));
 b.setAttribute('aria-label',defs[j].name+' · '+o.condition);
 b.onclick=()=>{
  const flags=key.split('');flags[j+1]=o.state?'0':'1';
  key=flags.join('');flash=chosen=j;render();$(id).focus({preventScroll:true});
 };
}
function overview(){
 const s=current();
 stats('stats',{'Policies evaluated':s.observations.length,'ACCEPT':s.accepted,'REJECT':s.rejected,
 'Debug lock':s.lock,'States evaluated':D.summary.states+' / '+2**defs.length});
 $('cards').replaceChildren();
 s.observations.forEach((o,j)=>{
  const card=el('article',$('cards'),null,j===flash?'changed':'');
  const top=el('div',card,null,'line'),label=el('div',top,null,'label');
  const icon=svg('svg',label,{viewBox:'0 0 24 24',width:35,height:35,'aria-hidden':true});
  svg('path',icon,{d:icons[j],fill:'none',stroke:'currentColor','stroke-width':1.8,'stroke-linejoin':'round'});
  el('h2',label,defs[j].name);top.append(badge(o.outcome));
  const input=el('div',card,null,'line');el('code',input,o.condition);toggle(input,j);
  el('p',card,o.reason);
  const base=el('div',card,null,'line');el('small',base,o.origin);
  const b=el('button',base,'Details →','details');b.setAttribute('aria-label','Details for '+defs[j].name);
  b.onclick=()=>{chosen=j;go(1)};
 });
 const m=D.demo;
 text('bridge','Separate M5 example · Display observed '+m.value+' points. Later, the permission-off profile returned '+m.outcome+'. '+m.scope);
}
function inspect(){
 const o=current().observations[chosen],d=defs[chosen];
 $('policy').selectedIndex=chosen;$('flip').replaceChildren();toggle($('flip'),chosen);
 text('rule',d.name+' · '+o.kind);text('purpose',d.purpose);
 const root=$('diagram');root.replaceChildren();
 function box(x,y,w,label,active,fill){
  const color=active?'#1e54b9':'#657b90';
  svg('rect',root,{x,y,width:w,height:58,rx:10,fill,stroke:color,'stroke-width':active?2.5:1});
  svg('text',root,{x:x+w/2,y:y+35,'text-anchor':'middle',fill:active?'#103e87':'#54687b','font-size':16,'font-weight':600},label);
 }
 svg('path',root,{d:'M204 118H251',stroke:'#245bcb','stroke-width':3});
 box(4,89,200,o.condition,true,'#eff5ff');box(251,89,126,'Evaluate',true,'#e4efff');
 const truth=D.truth.filter(r=>r.kind===o.kind);
 for(const [j,r] of truth.entries()){
  const y=j===0?49:187,on=r.state===o.state;
  const color=on?'#245bcb':'#9db0c4';
  svg('path',root,{d:'M377 118 H412 V'+y+' H551',stroke:color,fill:'none','stroke-width':on?3:1.4,'stroke-dasharray':on?'none':'5 4'});
  svg('path',root,{d:'M541 '+(y-6)+'l10 6 -10 6Z',fill:color});
  svg('text',root,{x:477,y:y-10,fill:on?'#123e8a':'#596d83','text-anchor':'middle','font-size':15},(on?'Selected · ':'')+r.state);
  box(552,y-29,163,r.reference,on,on?'#dcf4ed':'#f4f7fb');
 }
 table('truth',['Condition','Rule outcome','Branch'],truth.map(r=>[String(r.state),badge(r.reference),r.state===o.state?'Selected':'Inactive']),j=>truth[j].state===o.state);
 $('why').replaceChildren();$('why').append(badge(o.outcome));el('p',$('why'),o.explanation);
 el('code',$('why'),o.observation_id);text('limits',o.limitation);
}
function compare(){
 const a=D.states[$('left').value],b=D.states[$('right').value];
 const changed=defs.map((_,j)=>a.observations[j].outcome!==b.observations[j].outcome);
 const n=changed.filter(Boolean).length;
 stats('difference',{'Changed inputs':defs.filter(d=>a.inputs[d.field]!==b.inputs[d.field]).length,
 'Changed observations':n,'Unchanged observations':defs.length-n});
 table('pairs',['Condition','A · input','A · observation','B · input','B · observation','Difference'],
  defs.map((d,j)=>[d.field,String(a.inputs[d.field]),badge(a.observations[j].outcome),
   String(b.inputs[d.field]),badge(b.observations[j].outcome),changed[j]?'Changed':'Unchanged']),j=>changed[j]);
}
function matching(){
 const query=$('query').value.toLowerCase().trim();
 return Object.values(D.states).filter(r=>(r.id+' '+(r.name||'')).toLowerCase().includes(query)&&
 r.observations.some(o=>(!$('filter').value||o.kind===$('filter').value)&&(!$('outcome').value||o.outcome===$('outcome').value)));
}
function browse(){
 const rows=matching();text('found',rows.length+' states');$('filtered').disabled=!rows.length;
 table('records',['State',...defs.map(d=>d.name)],rows.map(r=>{
  const b=document.createElement('button');b.textContent=r.id;
  b.onclick=()=>{key=r.id;flash=-1;go(0)};
  return [b,...r.observations.map(o=>badge(o.outcome))];
 }),j=>rows[j].id===key);
}
function coverage(){
 const s=D.summary,i=D.isolation,r=D.repeat;
 stats('metrics',{'Policies':s.policies,'States':s.states,'Observations':s.observations,
 'Directed changes':i.directed,'Repetitions':r.repetitions,'Inconsistent':s.inconsistent});
 for(const id of ['summary','isolation','browse']){
  $(id==='summary'?'coveragePanel':id+'Panel').hidden=page!==id;
  $(id).classList.toggle('active',page===id);
 }
 function distribution(k,b){
  const row=D.coverage.find(x=>x.kind===k&&x.state===b);
  return ['ACCEPT','REJECT','LOCKED','UNLOCKED'].filter(v=>row[v]).map(v=>row[v]+' '+v).join(', ');
 }
 table('balance',['Policy','True','False','States','Reference agreement'],defs.map(d=>{
  const rows=D.coverage.filter(c=>c.kind===d.kind),total=rows.reduce((v,x)=>v+x.total,0);
  return [d.kind,distribution(d.kind,true),distribution(d.kind,false),total,rows.reduce((v,x)=>v+x.agreement,0)+' / '+total];
 }));
 const body=table('matrix',['Input ↓',...defs.map(d=>d.name)],defs.map(d=>{
  const edges=D.transitions.filter(t=>t.field===d.field);
  return [d.field,...defs.map(p=>edges.reduce((v,e)=>v+e[p.kind],0))];
 }));
 for(const td of body.querySelectorAll('td:not(:first-child)'))if(+td.textContent>0)td.className='diag';
 text('isotext',i.undirected+' unique transitions · '+i.corresponding+' corresponding changes · '+i.unrelated+' unrelated changes · '+i.missing+' missing changes');
 text('repeat',s.agreements+' / '+s.observations+' reference agreements · '+r.agreements+' / '+r.repetitions+' identical repetitions · Seed '+r.seed+' shuffle '+(r.shuffled_equal?'matched':'differed'));
 if(page==='browse')browse();
}
function render(){
 $('scenario').value=current().name?key:'';
 text('state',key);text('identity',current().name?'Named scenario':'Custom combination');
 views.forEach((name,j)=>$(name).hidden=view!==j);
 document.querySelectorAll('nav button').forEach((b,j)=>b.classList.toggle('active',view===j));
 [overview,inspect,compare,coverage][view]();
}
function go(j){view=j;render();window.scrollTo(0,0)}
function download(name,data,type){
 const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement('a');
 a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
}
function csv(rows){
 function cell(v){
  let s=String(v??'');if(typeof v==='string'&&/^\s*[=@+-]/.test(v))s="'"+v;
  return '"'+s.replaceAll('"','""')+'"';
 }
 const keys=Object.keys(rows[0]);
 return [keys,...rows.map(r=>keys.map(k=>r[k]))].map(row=>row.map(cell).join(',')).join('\r\n');
}
function reset(){
 if(document.fullscreenElement)document.exitFullscreen();
 scene=-1;document.body.classList.remove('touring');$('guide').hidden=true;text('present','Present');
 key=D.named[0];chosen=0;flash=-1;page='summary';$('left').value=key;$('right').value=D.named[1];
 for(const id of ['query','filter','outcome'])$(id).value='';
 go(0);
}
function tour(j){
 scene=Math.min(9,Math.max(0,j));document.body.classList.add('touring');$('guide').hidden=false;text('present','Exit');
 key=D.named[scene===4?4:scene===2||scene===3?1:0];chosen=scene===4?3:0;flash=scene===2?0:-1;
 $('left').value=D.named[0];$('right').value=D.named[1];page=scene===6?'isolation':scene===7?'browse':'summary';
 $('query').value=$('filter').value=$('outcome').value='';
 const captions=['Six independent fictional conditions.',current().accepted+' accepted · lock reported separately.',
  'Permission off → '+current().observations[0].outcome+'. Other flags remain true.',
  'Follow the selected permission branch.',current().lock+' describes a fictional local flag.',
  'Compare the same profiles side by side.',D.isolation.unrelated+' unrelated changes in the isolation experiment.',
  D.summary.states+' states · select any profile to inspect.',D.summary.observations+' observations · '+D.repeat.agreements+' identical repetitions.',
  'M7 will compare expectations with observations. M5 delivery and policy labels remain separate.'];
 text('caption',(scene+1)+' / 10 · '+captions[scene]);
 $('prev').disabled=scene===0;$('next').disabled=scene===9;
 go([0,0,0,1,1,2,3,3,3,0][scene]);
}
const named=D.named.map(k=>[k,D.states[k].name]);
options('scenario',[['','Custom combination'],...named]);$('scenario').options[0].disabled=true;
options('left',named);options('right',named);
options('policy',defs.map(d=>[d.kind,d.name]));
options('filter',[['','All policies'],...defs.map(d=>[d.kind,d.name])]);
options('outcome',[['','All outcomes'],...Object.keys(D.summary.outcomes).map(k=>[k,k])]);
document.querySelectorAll('nav button').forEach((b,j)=>b.onclick=()=>go(j));
$('scenario').onchange=e=>{key=e.target.value;flash=-1;if(view===2)$('left').value=key;render()};
$('policy').onchange=e=>{chosen=e.target.selectedIndex;inspect()};
$('left').onchange=$('right').onchange=compare;
$('swap').onclick=()=>{const a=$('left').value;$('left').value=$('right').value;$('right').value=a;compare()};
for(const id of ['summary','isolation','browse'])$(id).onclick=()=>{page=id;coverage()};
$('query').oninput=$('filter').onchange=$('outcome').onchange=browse;
$('export').onclick=()=>download(key+'.json',JSON.stringify(current(),null,2),'application/json');
$('filtered').onclick=()=>download('profiles.csv',csv(matching().flatMap(r=>r.observations.map(o=>({...o,...r.inputs})))),'text/csv');
$('reset').onclick=$('ordinary').onclick=reset;
$('present').onclick=()=>scene<0?tour(0):reset();
$('next').onclick=()=>tour(scene+1);$('prev').onclick=()=>tour(scene-1);$('restart').onclick=()=>tour(0);
$('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen?.().catch(()=>{});
document.onkeydown=e=>{
 if(scene<0)return;
 if(e.key==='Escape')reset();
 if(['SELECT','INPUT'].includes(e.target.tagName))return;
 if(e.key==='ArrowRight')tour(scene+1);
 if(e.key==='ArrowLeft')tour(scene-1);
};
reset();
