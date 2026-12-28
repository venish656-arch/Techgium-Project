function robust(){
 const a=S.states,m=S.metrics;
 cards(M,{Scenarios:m.completion[1],Executed:m.relations[1],Satisfied:a.PASS||0,Failed:a.FAIL||0,'Not applicable':a.NA||0,Errors:a.ERROR||0,Contained:m.containment.slice(0,2).join('/'),Serialization:m.serialization.slice(0,2).join('/')});
 note(M,'Metamorphic testing changes one input and checks a predicted relationship. MR13–15 use controlled test doubles. A passing relation can require a FAIL or ERROR verdict.');
 const f=box(M);
 const records=D.relations.filter(x=>x.scenario===sid);
 pick(f,'relation',Object.fromEntries(records.map((x,i)=>[i+1,x.relation+' · '+x.name])),mr,k=>{mr=+k;render()});
 for(const [i,t] of [[2,'Reverse'],[4,'Subset'],[5,'Empty'],[6,'Rename'],[13,'Unavailable'],[14,'Mismatch'],[15,'Restore']])btn(f,t,()=>{mr=i;render()});
 const x=records[mr-1],p=el(M,'article');
 badge(p,x.state);el(p,'h2',sid+'  /  '+x.relation+' • '+x.name);
 el(p,'p','Requires '+x.precondition+' • Expected: '+x.expected+' • '+x.reason+' • Changed: '+(x.changed.join(', ')||'none'));
 const pair=box(p,'split');
 for(const [name,data] of [['Original',x.before],['Transformed',x.after]]){
 const side=box(pair,'');el(side,'strong',name+' • '+Object.keys(data).length+' cases');
 const line=box(side);Object.entries(data).forEach(([k,v])=>el(line,'span',k+' '+v.status,'tag '+v.status));
 if(!Object.keys(data).length)el(side,'small',x.state==='NA'?'Not applicable':'Empty results')}
 const detail=el(p,'details');el(detail,'summary','Inspect full before and after records');el(detail,'pre',pretty(x));
 const lab=el(M,'article');el(lab,'h2','Scenario × transformation   /   ✓ satisfied · — not applicable');
 const names=Object.keys(D.runs);
 table(lab,['ID',...records.map(r=>r.relation)],names.map(k=>[k,...D.relations.filter(r=>r.scenario===k).map((r,i)=>c=>{
 const n=btn(c,({PASS:'✓',NA:'—',FAIL:'×',ERROR:'!'})[r.state],()=>{mr=i+1;choose(k,3)},'','tag '+r.state+(sid===k&&mr===i+1?' active':''));
 n.title=k+' '+r.name+' '+r.state;n.setAttribute('aria-label',n.title)})]),'heat');
 const test=el(M,'article');el(test,'h2','Controlled test observations · S00 only');
 table(test,['Test','Targets','Expected','Observed','Isolated'],D.errors.map(e=>[e.mode,e.targets.join(', '),e.expected,e.records[e.targets[0]].status,e.ok]),'errors');
 el(test,'p',Object.values(S.negative).filter(Boolean).length+' / '+Object.keys(S.negative).length+' malformed contract examples rejected.');
}
function performanceView(){
 const stats=D.timing.stats, pipeline=stats.filter(x=>x.stage==='Pipeline');
 const sizes=pipeline.map(x=>x.interfaces);
 if(!sizes.includes(size))size=sizes[0];
 const rows=stats.filter(x=>x.interfaces===size), f=box(M);
 pick(f,'size',Object.fromEntries(sizes.map(n=>[n,n+' interfaces'])),size,v=>{size=+v;render()});
 btn(f,'Samples CSV',()=>download('timings.csv',D.timing.samples),'csv');
 el(f,'small',D.env.os+' • '+D.env.arch+' • Python '+D.env.python+' • Local measurements only');
 const n=rows.find(x=>x.stage==='Pipeline');
 cards(M,{Cases:n.cases,Trials:n.n,'T3 median ms':rows[0].median.toFixed(3),'T4 median ms':rows[2].median.toFixed(3),'Pipeline median ms':n.median.toFixed(3),'Pipeline p95 ms':n.p95.toFixed(3)});
 const pair=box(M,'split');
 function chart(title,series){
 const p=el(pair,'article');el(p,'h2',title);
 const g=svg(p,550,202,title),max=Math.max(...series.flatMap(y=>y.values));
 series.forEach(({name,values},j)=>{
 const y=30*j;
 shape(g,'text',{x:1,y:y+19,fill:'#16324b'},name);
 values.forEach((v,i)=>{
 const bar=shape(g,'rect',{x:72,y:y+2+i*11,width:v/max*305,height:9,rx:2,fill:i?'#2970be':'#008475'});
 shape(bar,'title',{},name+' · '+v.toFixed(4)+' ms')});
 shape(g,'text',{x:390,y:y+19,fill:'#16324b'},values.map(v=>v.toFixed(2)).join(' / '))})}
 chart('Interfaces → median / p95 · ms',pipeline.map(r=>({name:r.interfaces+'',values:[r.median,r.p95]})));
 chart('T3 / T4 median · ms',sizes.map(x=>({name:String(x),values:stats.filter(r=>r.interfaces===x&&['T3','T4'].includes(r.stage)).map(r=>r.median)})));
 const p=el(M,'article');el(p,'h2','Pipeline samples · ms');
 const values=D.timing.samples.filter(x=>x.interfaces===size&&x.stage==='Pipeline').map(x=>x.ns/1e6);
 const g=svg(p,1100,94,'Trial duration in milliseconds');
 values.forEach((x,j)=>{const h=x/Math.max(...values)*68;const b=shape(g,'rect',{x:8+j*36,y:70-h,width:25,height:h,rx:2,fill:'#117b89'});
 shape(b,'title',{},'Trial '+(j+1)+' • '+x+' ms');shape(g,'text',{x:11+j*36,y:90,fill:'#234766','font-size':12},j+1)});
 table(p,['Stage','Interfaces','Cases','Median ms','p95 ms','Min ms','Max ms'],rows.map(r=>[r.stage,r.interfaces,r.cases,...['median','p95','minimum','maximum'].map(k=>r[k].toFixed(4))]),'bench');
 const all=el(p,'details');el(all,'summary','All workload sizes and sample values');
 table(all,['Interfaces','Cases','Median ms','p95 ms'],pipeline.map(r=>[r.interfaces,r.cases,r.median,r.p95]));
 el(all,'pre',pretty(values));
 note(M,'Three warm-ups • 30 trials • perf_counter_ns • nearest-rank p95. Direct pipeline timing includes boundary checks. Stages overlap. File export and rendering excluded. No latency guarantee.');
}
const scenes=[
 [0,0,'The two public adapters share one in-memory contract.'],
 [0,1,'Inspect inert source text and the fictional architecture.'],
 [0,3,'Function associations provide context, not execution evidence.'],
 [0,4,'Observe design reviews and separate testable requirements.'],
 [1,0,'Join Plan cases to Results by ID.'],
 [0,6,'T4 delegates to the native M7 comparison and M6 observations.'],
 [2,0,'Follow a requirement from its interface to its verdict.'],
 [3,2,'Reversing input order preserves results by case identity.'],
 [3,13,'A controlled missing observation changes one verdict to ERROR.'],
 [4,0,'Read measured timing and limits. M9 still requires team workflow verification.']
];
function tour(j){
 stop();const g=$('guide');g.replaceChildren();scene=j;g.hidden=j<0;
 if(j<0){if(document.fullscreenElement)document.exitFullscreen();reset();return}
 const [v,i,t]=scenes[j];choose('S00',v);
 stage=v===0?i:0;mr=v===3?i:1;object='Plan';render();
 el(g,'strong',(j+1)+' / '+scenes.length+'   '+t);
 btn(g,'Previous',()=>tour(Math.max(j-1,0)));btn(g,'Next',()=>tour(Math.min(j+1,9)),'advance');
 btn(g,'Restart',()=>tour(0));btn(g,'Fullscreen',()=>document.documentElement.requestFullscreen?.().catch(()=>{}),'full');btn(g,'Exit',()=>tour(-1));
 window.scrollTo(0,0)
}
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'){tour(-1);return}
 if(['SELECT','INPUT','TEXTAREA'].includes(e.target.tagName))return;
 const d=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;
 if(!d)return;
 if(scene>=0)tour(Math.max(0,Math.min(scene+d,9)));
 else if(view===0){stop();jump(Math.max(0,Math.min(7,stage+d)))}
});
reset();
