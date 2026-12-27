'use strict';
const $=id=>document.getElementById(id);
const record=JSON.parse($('record').textContent);
const components=['Sensor','Gateway','Display'];
const sections=['overview','evidence','reliability'];
const ms=n=>(n/1e6).toFixed(6);
const percent=(n,d)=>d?(100*n/d).toFixed(1)+'%':'N/A';
const text=(id,value)=>$(id).textContent=value;
const blank=v=>v??'—';
let run,index=0,view=0,selected='',timer=null,scene=-1,animation;
function el(tag,parent,label,cls){
 const node=document.createElement(tag);
 if(label!=null)node.textContent=label;
 if(cls)node.className=cls;
 parent.append(node);
 return node;
}
function svg(tag,parent,attrs,label){
 const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
 for(const [k,v] of Object.entries(attrs))node.setAttribute(k,v);
 if(label!=null)node.textContent=label;
 parent.append(node);
 return node;
}
function opts(id,items){
 $(id).replaceChildren();
 for(const [value,label] of items)$(id).add(new Option(label,value));
}
function stats(id,obj){
 $(id).replaceChildren();
 for(const [k,v] of Object.entries(obj)){
  const card=el('div',$(id),null,'stat');
  el('small',card,k);el('b',card,v);
 }
}
function drawNodes(){
 const icons=['M6 22a16 16 0 1 1 28 0M20 21L31 10M14 30H26',
 'M4 10H36L29 3M36 24H4L11 31M9 17H31',
 'M3 3H37V26H3ZM20 26V33M10 33H30M10 16L16 11L22 19L29 9'];
 components.forEach((name,j)=>{
  const g=svg('g',$('nodes'),{id:name,transform:'translate('+(5+410*j)+' 6)',role:'button',tabindex:0,'aria-label':'Virtual '+name+' ECU'});
  svg('rect',g,{width:290,height:145,rx:13,stroke:'#a9bed4',fill:'#fff','stroke-width':1.5});
  svg('path',g,{d:icons[j],transform:'translate(15 15) scale(.85)',stroke:'#245bcb',fill:'none','stroke-width':2.7,'stroke-linecap':'round'});
  svg('text',g,{x:61,y:35,fill:'#102a43','font-size':19,'font-weight':650},'Virtual '+name+' ECU');
  svg('text',g,{id:name+'Value',x:18,y:82,fill:'#102a43','font-size':29,'font-weight':700});
  svg('text',g,{id:name+'Info',x:18,y:108,fill:'#3d5975','font-size':15});
  svg('text',g,{id:name+'Last',x:18,y:132,fill:'#0f766e','font-size':14,'font-weight':600});
  g.onclick=()=>{selected=selected===name?'':name;render()};
  g.onkeydown=e=>{if(e.key==='Enter')g.onclick()};
 });
}
function move(e){
 animation?.cancel();$('motion').replaceChildren();
 if(view!==0||!['SENSOR_SENT','GATEWAY_FORWARDED'].includes(e.category))return;
 const x=e.category==='SENSOR_SENT'?307:717;
 const dot=svg('g',$('motion'),{});
 svg('circle',dot,{cx:x,cy:80,r:15,fill:'#2057c9'});
 svg('text',dot,{x,y:85,fill:'white','text-anchor':'middle','font-size':14},e.value);
 if(!matchMedia('(prefers-reduced-motion: reduce)').matches)
  animation=dot.animate([{transform:'translateX(0px)'},{transform:'translateX(88px)'}],
    {duration:780/Number($('speed').value),fill:'forwards'});
 else dot.setAttribute('transform','translate(44 0)');
}
function chart(id,series,count,width,height,reliability=false){
 const root=$(id);root.replaceChildren();
 const max=Math.max(1,...series.flat().map(p=>p[1]))*1.1;
 const x=i=>51+(width-77)*(i-1)/Math.max(1,count-1);
 const y=v=>height-30-(height-47)*v/max;
 const label=(a,b,v)=>svg('text',root,{x:a,y:b,fill:'#475f78','font-size':14,'text-anchor':'middle'},v);
 for(let j=0;j<=2;j++){
  const v=max*j/2;
  svg('line',root,{x1:46,x2:width-15,y1:y(v),y2:y(v),stroke:'#d6e2ec'});
  label(21,y(v)+4,v.toFixed(reliability?2:1));
 }
 for(let i=1;i<=count;i++)if(i===1||i===count||i%Math.ceil(count/8)===0)label(x(i),height-8,i);
 series.forEach((points,j)=>{
  const color=j?'#0f766e':'#245bcb';
  svg('polyline',root,{points:points.map(([i,v])=>x(i)+','+y(v)).join(' '),fill:'none',stroke:color,'stroke-width':2,'stroke-dasharray':j?'5 4':'none'});
  for(const [i,v] of points){
   const mark=j?svg('rect',root,{x:x(i)-6,y:y(v)-6,width:12,height:12,fill:'none',stroke:color,'stroke-width':2,transform:'rotate(45 '+x(i)+' '+y(v)+')'}):
   svg('circle',root,{cx:x(i),cy:y(v),r:reliability?3:4,fill:color});
   svg('title',mark,{},(reliability?'Run ':j?'Display ':'Sensor ')+i+' · '+v+(reliability?' ms':' points'));
  }
 });
}
function reliability(){
 const r=record.reliability;
 stats('results',{'Complete runs':r.complete,Incomplete:r.incomplete,Readings:r.completed+'/'+r.requested,
 'Completion':percent(r.completed,r.requested),Timeouts:r.timeouts,Errors:r.errors,
 'Median ms':r.median_ms.toFixed(4),'Mean ms':r.mean_ms.toFixed(4)});
 chart('durations',[record.durations_ms.map((v,j)=>[j+1,v])],r.runs,1040,238,true);
 text('variation','Run index 1–'+r.runs+'   ·   Minimum '+r.min_ms.toFixed(4)+' ms   ·   Maximum '+r.max_ms.toFixed(4)+' ms   ·   Sample SD '+r.sample_sd_ms.toFixed(4)+' ms   ·   Endpoints closed '+r.closed+'/'+r.opened);
}
const related=(e,name)=>!name||[e.source,e.destination].includes(name);
function timeline(events,current){
 const body=document.querySelector('tbody');body.replaceChildren();
 text('eventDetail','#'+current.event_id+' · '+current.category+' · '+current.elapsed_ns+' ns · '+current.description+' · '+current.status);
 for(const e of events){
  if(!related(e,$('component').value)||($('seq').value&&String(e.sequence)!==$('seq').value)||
    ($('category').value&&e.category!==$('category').value))continue;
  const tr=el('tr',body,null,e===current?'now':'');tr.tabIndex=0;
  for(const v of [e.event_id,ms(e.elapsed_ns),e.sequence,e.source,e.destination,e.category,e.value,e.description])el('td',tr,blank(v));
  tr.onclick=()=>seek(e.event_id-1);
  tr.onkeydown=ev=>{if(ev.key==='Enter')tr.onclick()};
 }
 if(!body.children.length)el('td',el('tr',body),'No matching observations at this point.').colSpan=8;
 const scroller=document.querySelector('.scroll');
 scroller.style.maxHeight='';
 const row=body.firstElementChild.getBoundingClientRect().height;
 const header=document.querySelector('thead').getBoundingClientRect().height;
 if(row && scroller.scrollHeight>scroller.clientHeight){
  const rows=Math.max(1,Math.floor((scroller.clientHeight-header)/row));
  scroller.style.maxHeight=Math.round(header+rows*row+1)+'px';
 }
 scroller.scrollTop=scroller.scrollHeight;
}
function render(){
 const events=run.events.slice(0,index+1),e=events.at(-1);
 const all=k=>events.filter(x=>x.category===k);
 const sent=all('SENSOR_SENT'),received=all('GATEWAY_RECEIVED'),forward=all('GATEWAY_FORWARDED'),
 display=all('DISPLAY_RECEIVED'),updates=all('DISPLAY_UPDATED');
 const finished=e.category==='RUN_COMPLETED',n=run.summary.requested;
 const done=finished?run.summary.completed:updates.length;
 $('progress').max=run.events.length;$('progress').value=index+1;
 text('counter',(index+1)+' / '+run.events.length);
 $('prev').disabled=index===0;$('next').disabled=finished;
 $('jump').value=String(e.sequence||'');
 text('clock','Measured · '+ms(e.elapsed_ns)+' ms');
 text('run','Run '+run.run_id);
 text('play',timer?'Pause':'Play');
 components.forEach((name,j)=>{
  const last=[sent,received,updates][j].at(-1);
  const own=events.filter(x=>x.category.startsWith(name.toUpperCase()+'_')).at(-1);
  $(name).classList.toggle('current',e===own);
  $(name).classList.toggle('selected',name===selected);
  text(name+'Value',j===1?'In '+blank(last?.value)+'  /  Out '+blank(forward.at(-1)?.value):blank(last?.value)+' pts');
  text(name+'Info',[
   'Sequence '+blank(last?.sequence)+'   ·   Sent '+sent.length,
   'Received '+received.length+'   ·   Relayed '+forward.length,
   'Received #'+blank(display.at(-1)?.sequence)+'   ·   Updates '+updates.length][j]);
  text(name+'Last',own?own.category.replaceAll('_',' '):'Awaiting observation');
 });
 $('observation').replaceChildren();
 el('b',$('observation'),'#'+e.event_id+'   '+e.category);
 el('span',$('observation'),e.description);
 el('span',$('observation'),finished?run.status:e.sequence?'Reading '+e.sequence+'   ·   '+blank(e.value)+' pts':'Ready');
 stats('stats',{Requested:n,Completed:done,'Gateway in':received.length,Forwarded:forward.length,
 'Display in':display.length,Timeouts:all('TIMEOUT').length,Errors:all('EXECUTION_ERROR').length,Completion:percent(done,n)});
 chart('readings',[sent,updates].map(rows=>rows.map(x=>[x.sequence,x.value])),n,680,160);
 text('detailTitle',selected?selected+' · related observations':'Recent observations');
 const panel=$('details');panel.replaceChildren();
 if(selected)el('small',panel,{Sensor:'Broadcasts the next fictional comfort point.',Gateway:'Receives and relays the same sequence and value.',Display:'Updates only after observing gateway output.'}[selected]);
 const recent=events.filter(x=>related(x,selected)).slice(selected?-3:-4);
 if(!recent.length)el('p',panel,'No related observations yet.');
 for(const r of recent){
  const b=el('button',panel,null,e===r?'now':'');
  el('span',b,'#'+r.event_id+'  '+r.category);el('span',b,ms(r.elapsed_ns)+' ms');
  b.onclick=()=>seek(r.event_id-1);
 }
 if(view===1)timeline(events,e);
 move(e);
}
function tab(j){
 view=j;sections.forEach((id,k)=>$(id).hidden=k!==j);
 document.querySelectorAll('nav button').forEach((b,k)=>b.classList.toggle('active',j===k));
 render();
}
function stop(){clearInterval(timer);timer=null;animation?.pause();text('play','Play')}
function seek(i){stop();index=Math.max(0,Math.min(run.events.length-1,i));render()}
function play(){
 if(timer)return stop();
 if(index===run.events.length-1)seek(0);
 animation?.play();
 timer=setInterval(()=>{
  index++;
  if(index===run.events.length-1)stop();
  render();
 },1050/Number($('speed').value));
 text('play','Pause');
}
function clearFilters(){for(const id of ['seq','component','category'])$(id).value=''}
function load(key){
 stop();run=record.scenarios[key];selected='';index=0;$('scenario').value=key;
 const seq=run.inputs.map((_,j)=>[j+1,'Reading '+(j+1)]);
 opts('seq',[['','All readings'],...seq]);opts('jump',[['','Jump to…'],...seq]);
 opts('category',[['','All categories'],...[...new Set(run.events.map(e=>e.category))].map(k=>[k,k])]);
 clearFilters();tab(0);
}
function download(filename,body,type){
 const url=URL.createObjectURL(new Blob([body],{type}));
 const a=document.createElement('a');a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
}
function exportCSV(){
 const keys=Object.keys(run.events[0]);
 function cell(v){
  let s=String(v??'');
  if(typeof v==='string'&&/^\s*[=+@-]/.test(s))s="'"+s;
  return '"'+s.replaceAll('"','""')+'"';
 }
 const rows=[keys,...run.events.map(e=>keys.map(k=>e[k]))];
 download('events.csv',rows.map(r=>r.map(cell).join(',')).join('\r\n'),'text/csv');
}
const captions=['Three virtual endpoints share one isolated broadcast channel.',
 'The sensor sent an ordinary comfort reading.','The gateway observed the reading.',
 'The gateway forwarded the same sequence.','The display received the relay and updated its local history.',
 'Follow one reading through five recorded operations.','Compare circles and diamonds across the completed sequence.',
 'Independent repeats measure local execution time.','Communication only. Defensive checks and verdicts remain pending M6–M8.'];
function tour(j){
 scene=Math.max(0,Math.min(8,j));load('5');
 document.body.classList.add('touring');$('guide').hidden=false;text('tour','Exit');
 text('caption',(scene+1)+' / 9   ·   '+captions[scene]);
 $('back').disabled=scene===0;$('ahead').disabled=scene===8;
 tab(scene===5?1:scene===7?2:0);
 seek([0,1,2,3,5,5,run.events.length-1,0,run.events.length-1][scene]);
 window.scrollTo(0,0);
}
function exit(){
 scene=-1;stop();document.body.classList.remove('touring');$('guide').hidden=true;text('tour','Present');
 if(document.fullscreenElement)document.exitFullscreen();
}
opts('scenario',Object.keys(record.scenarios).map(k=>[k,k+' reading'+(k==='1'?'':'s')]));
opts('component',[['','All components'],...components.map(k=>[k,k])]);
document.querySelectorAll('nav button').forEach((b,j)=>b.onclick=()=>tab(j));
$('scenario').onchange=e=>{exit();load(e.target.value)};
$('play').onclick=play;
$('speed').onchange=()=>{if(timer){stop();play()}};
$('next').onclick=()=>seek(index+1);$('prev').onclick=()=>seek(index-1);
$('restart').onclick=()=>seek(0);$('end').onclick=()=>seek(run.events.length-1);
$('jump').onchange=e=>seek(Math.max(0,run.events.findIndex(x=>x.sequence===Number(e.target.value))));
$('reset').onclick=()=>{exit();$('speed').value='1';load('5')};
$('all').onclick=()=>{selected='';render()};
for(const id of ['seq','component','category'])$(id).onchange=render;
$('clear').onclick=()=>{clearFilters();render()};
$('csv').onclick=exportCSV;
$('json').onclick=()=>download('events.json',JSON.stringify(run.events),'application/json');
$('summary').onclick=()=>download('summary.json',JSON.stringify({run_id:run.run_id,...run.summary}),'application/json');
$('tour').onclick=()=>scene<0?tour(0):exit();
$('ahead').onclick=()=>tour(scene+1);$('back').onclick=()=>tour(scene-1);
$('again').onclick=()=>tour(0);
$('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen?.().catch(()=>{});
document.onkeydown=e=>{
 if(e.target.tagName==='SELECT')return;
 if(e.key==='Escape'&&scene>=0)exit();
 if(e.key==='ArrowRight')scene>=0?tour(scene+1):seek(index+1);
 if(e.key==='ArrowLeft')scene>=0?tour(scene-1):seek(index-1);
 if(e.code==='Space'){e.preventDefault();play()}
};
drawNodes();reliability();load('5');
