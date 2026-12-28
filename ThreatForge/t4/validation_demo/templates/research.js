function lab(rows){
 note(main,'Controlled synthetic observation experiment • Select artificial evidence to test classification. No ECU is modified.');
 const choices=box(main,'third'),code=D.profiles[key]?key:'000000';
 rows.forEach((r,i)=>select(el(choices,'label',r.id+' · '+r.kind),'digit'+i,
 {0:'Reference observation',1:'Synthetic discrepancy',2:'Observation unavailable'},code[i],v=>choose(code.slice(0,i)+v+code.slice(i+1),3,i)));
 const f=box(main);
 for(const [t,k] of Object.entries(presets).slice(1,6))button(f,t,()=>choose(k));
 button(f,'Reproducible example',()=>choose('021102'));
 button(f,'Compare baseline',()=>choose(key,4),'baseline','primary');
 summary(main,rows);listing(el(main,'article'),rows);
 el(main,'small','Highlighted rows differ from native outcomes. Inspect for case-level evidence.');
}
function changes(rows){
 return rows.map(r=>{const t=D.restored[r.id];return {id:r.id,expected:r.expected,before:r.actual,previous:r.status,after:t.actual,restored:t.status,changed:r.status!==t.status}})
}
function restore(rows){
 note(main,'Reference restoration and revalidation • Replay of two Python evaluations. Synthetic records only. No automated repair.');
 const f=box(main),panel=box(main,'replay');
 const replay=()=>{
 panel.replaceChildren();panel.classList.remove('replay');void panel.offsetWidth;panel.classList.add('replay');
 const pair=box(panel,'split'), after=get('restored'),diff=changes(rows);
 for(const [t,data] of [['Before · selected profile',rows],['After · restored reference',after]]){
 const p=el(pair,'article');el(p,'h2',t);summary(p,data)}
 const n=diff.filter(x=>x.changed).length;
 const delta=fn=>{const a=fn(rows),b=fn(after);return Number.isFinite(b-a)?((b-a)*100).toFixed(1)+' pp':'N/A'};
 const ok=x=>x.filter(r=>r.status!=='ERROR').length;
 note(panel,n+' changed • '+(rows.length-n)+' unchanged • '+after.filter(r=>r.status!=='PASS').length+' unresolved • Coverage Δ '+delta(x=>ok(x)/x.length)+' • Satisfaction Δ '+delta(x=>stats(x).PASS/ok(x)));
 table(el(panel,'article'),['Case','Expected','Before','Verdict','After','Verdict','Change'],diff.map(x=>[x.id,x.expected,x.before,c=>badge(c,x.previous),x.after,c=>badge(c,x.restored),x.changed?'Changed':'Same']),'comparison',i=>diff[i].changed);
 };
 button(f,'Restore reference and show revalidation',replay,'restore','primary');
 button(f,'Replay',replay);button(f,'Reset example',()=>choose('100000'));
 button(f,'Comparison CSV',()=>download('comparison.csv',changes(rows)));
 replay();
}
function matrix(p,title,keys,values,interactive){
 el(p,'h2',title);
 const rows=values.map((r,i)=>Object.fromEntries([['row',keys[i]],...keys.map((k,j)=>[k,r[j]])]));
 table(p,['↓ / →',...keys],values.map((r,i)=>[keys[i],...r.map((v,j)=>interactive?c=>button(c,v,()=>examples(i,j)):v)]),interactive?'confusion':'isolation');
 const result=box(p);button(p,'Matrix CSV',()=>download(title+'.csv',rows));
 function examples(i,j){
 result.replaceChildren();
 const hits=Object.keys(D.profiles).filter(k=>get(k).some((r,t)=>D.reference[r.expected][+k[t]][1]===labels[i]&&r.status===labels[j]));
 el(result,'small',hits.length+' profiles');
 hits.slice(0,3).forEach(k=>button(result,'P'+k,()=>choose(k,3)));
 }
}
function research(){
 const i=S.isolation;
 cards(main,{Profiles:S.exact+'/'+S.profiles,Classifications:S.agreement+'/'+S.classifications,'Contract valid':S.contract_valid,'Unexpected PASS':S.unexpected.PASS,Transitions:i.directed,'Unique pairs':i.unique});
 const pair=box(main,'split'),a=el(pair,'article'),b=el(pair,'article');
 matrix(a,'Reference ↓ / computed →',labels,S.confusion,true);
 el(a,'p','Select any cell for example profiles. '+S.repeat.trials.filter(Boolean).length+'/'+S.repeat.trials.length+' repeated runs matched • Seed '+S.repeat.seed+' • Shuffle '+S.repeat.shuffle);
 matrix(b,'Changed input ↓ / verdict →',ids,i.matrix,false);
 el(b,'p','Diagonal = corresponding changes • '+i.missing+' missing • '+i.unrelated+' unrelated • '+i.unstable+' unstable explanations');
 const p=el(main,'article'),f=box(p);el(f,'h2','Validation time · milliseconds');
 button(f,'Summary JSON',()=>download('summary.json',S));
 const a1=svg(p,1100,184,'Median teal and p95 blue by number of cases');
 const times=D.timing.filter(r=>r.stage==='complete'),scale=700/Math.max(...times.map(r=>r.p95));
 times.forEach((r,j)=>{
 shape(a1,'text',{x:4,y:20+j*30},r.size+' cases');
 for(const [k,y,color] of [['median',3,'#008678'],['p95',13,'#4269b9']])shape(a1,'rect',{x:110,y:y+30*j,width:scale*r[k],height:8,fill:color});
 shape(a1,'text',{x:835,y:20+j*30},'Median '+r.median.toFixed(3)+' / p95 '+r.p95.toFixed(3))});
 note(main,'Finite, related synthetic profiles. Deterministic comparison checks do not establish security effectiveness. No hardware or independent field evaluation.');
}
const scenes=[
 [0,'native','Six fictional requirements. All evidence is precomputed offline.'],
 [1,'native','T3 supplies the requirement. M6 independently evaluates the condition.'],
 [0,'native','Read coverage and satisfaction separately.'],
 [3,'100000','Replace one synthetic reading and inspect the highlighted row.'],
 [1,'100000','FAIL means an available observation differs.'],
 [2,'100000','Follow the selected requirement back to the review.'],
 [1,'200000','ERROR means no valid observation.'],
 [4,'120010','Restore reference evidence. No physical remediation occurs.'],
 [5,'native','Read the classification and isolation diagonals.'],
 [5,'native','Repeated finite model checks establish consistency within this experiment.']
];
function tour(n){
 scene=n;const p=$('tour');p.replaceChildren();p.hidden=n<0;
 if(n<0){if(document.fullscreenElement)document.exitFullscreen();reset();return}
 const [v,k,t]=scenes[n];choose(k,v);
 el(p,'strong',(n+1)+' / '+scenes.length+' · '+t);
 button(p,'Previous',()=>tour(Math.max(0,n-1)));
 button(p,'Next',()=>tour(Math.min(9,n+1)),'next');
 button(p,'Restart',()=>tour(0));
 button(p,'Fullscreen',()=>document.documentElement.requestFullscreen?.().catch(()=>{}),'full');
 button(p,'Exit',()=>tour(-1));window.scrollTo(0,0);
}
document.addEventListener('keydown',e=>{
 if(scene<0)return;
 if(e.key==='Escape')tour(-1);
 if(e.target.tagName==='SELECT')return;
 if(e.key==='ArrowRight')tour(Math.min(9,scene+1));
 if(e.key==='ArrowLeft')tour(Math.max(0,scene-1))
});
render();
