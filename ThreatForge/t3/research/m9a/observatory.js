const D=JSON.parse(document.querySelector('#data').textContent), $=id=>document.getElementById(id)
const views=['Research Overview','Algorithm Arena','Evidence Explorer','Generalization Lab','Metadata Degradation Lab','Robustness & Error Analysis','Performance Observatory','Decision Centre']
const areas=['All','D01','D02','D03','D04','D05','D06'], methods=Object.keys(D.methods), keys=['accuracy','precision','recall','f1','auto_precision','coverage','review_rate','unmatched_rate']
const scenes=[[0,'Can partial evidence support a reliable link?'],[2,'A3 uses fixed weights and zero for missing evidence.'],[0,'Compare historical evidence with the fresh split.'],[2,'Read the four availability indicators.'],[2,'AEM discounts sparse evidence by C raised to λ.'],[1,'Check both agreements and disagreements.'],[4,'Remove metadata from identical underlying signals.'],[3,'Examine transfer to excluded groups.'],[5,'Inspect improvements and remaining errors. No A5 regression on the scored holdout.'],[6,'Compare sessions before interpreting speed.'],[7,'Compare median matching cost with accuracy.'],[7,'Review contract implications before any change.']]
let S,exportRows
function reset(){S={v:0,split:'holdout',m:D.selected,a:'A3',domain:'All',scene:-1,metric:'accuracy',fold:'family',fi:0,size:50,session:'All',level:0,condition:'nested',error:'All',key:'',i:'',f:'',example:'original'};render()}
const el=(tag,parent,txt,cls)=>{let n=document.createElement(tag);if(txt!=null)n.textContent=txt;if(cls)n.className=cls;parent.append(n);return n}
const pct=n=>n==null?'N/A':(100*n).toFixed(2)+'%',num=n=>n==null?'N/A':(+n).toFixed(3)
function btn(p,label,fn,cls){let b=el('button',p,label,cls);b.onclick=fn;return b}
function select(p,name,k,opts){let l=el('label',p,name),s=el('select',l);s.id=k;for(let o of opts){let q=el('option',s,o);q.value=o;q.selected=String(o)==String(S[k])}s.onchange=()=>{S[k]=s.value;render()};return s}
function card(p,title,span=false){let n=el('section',p,null,span?'wide':'');el('h3',n,title);return n}
function table(p,headers,rows,fn){let t=el('table',el('div',p,null,'scroll')),r=el('tr',t);headers.forEach(h=>el('th',r,h));rows.forEach((row,j)=>{let a=el('tr',t);row.forEach((x,k)=>{let td=el('td',a);if(fn&&!k)btn(td,x,()=>fn(j));else td.textContent=x??'—'})});return t}
function bar(p,label,value,max=1,blue=false,fmt=pct){let r=el('div',p,null,'bar');el('span',r,label);let b=el('i',el('div',r));b.style.width=Math.max(0,100*value/(max||1))+'%';if(blue)b.style.background='#365dbe';el('strong',r,fmt(value))}
function plot(p,series,labels,fmt=pct){
 let ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');p.append(svg);svg.setAttribute('viewBox','0 0 520 185')
 function mark(tag,attrs,text){let n=document.createElementNS(ns,tag);for(let k in attrs)n.setAttribute(k,attrs[k]);n.textContent=text||'';svg.append(n);return n}
 let top=Math.max(.001,...series.flatMap(s=>s[1]).filter(Number.isFinite)),x=j=>70+406*j/Math.max(1,labels.length-1),y=v=>145-120*v/top
 for(let n of [0,.5,1]){mark('line',{x1:70,x2:490,y1:y(n*top),y2:y(n*top),stroke:'#dbe4ed'});mark('text',{x:1,y:y(n*top)+4},fmt(n*top))}
 labels.forEach((t,j)=>{if(labels.length<10||j%5==0)mark('text',{x:x(j),y:168,'text-anchor':'middle'},t+'')})
 series.forEach(([k,vs],i)=>{let color=['#365dbe','#00786b','#af510d'][i],prev
 vs.forEach((v,j)=>{if(v!=null){if(prev!=null)mark('line',{x1:x(j-1),x2:x(j),y1:y(prev),y2:y(v),stroke:color,'stroke-width':2.6});let c=mark('circle',{cx:x(j),cy:y(v),r:3.6,fill:color,'data-value':v});el('title',c,k+' '+fmt(v))}prev=v})
 el('b',p,k+'  '+fmt(vs.at(-1))+'    ').style.color=color})
}
function jump(v){S.v=v;window.scrollTo(0,0);render()}
function openRow(r){Object.assign(S,{key:r.key,i:r.interface,example:'original',f:'',domain:'All'});jump(2)}
function download(csv){
 let data=csv?[['Method',...keys],...D[S.split].map(r=>[r.method,...keys.map(k=>(S.domain=='All'?r:r.domains[S.domain])[k])])].map(r=>r.join(',')).join('\n'):JSON.stringify({filters:S,records:exportRows})
 let link=document.createElement('a');link.href=URL.createObjectURL(new Blob([data]));link.download=csv?'metrics.csv':'evidence.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000)
}
function scene(i){S.scene=i;if(i<0||i>=12){reset();return}S.m=i==1?'A3':D.selected;S.split='holdout';S.domain='All';S.example='original';jump(scenes[i][0])}
function render(){
 const g=$('grid'),nav=$('nav'),tools=$('tools'),tour=$('tour')
 for(let n of [g,nav,tools,tour])n.replaceChildren()
 views.forEach((v,j)=>btn(nav,'0'+(j+1)+'   '+v,()=>jump(j),j==S.v?'active':''))
 $('title').textContent=views[S.v]
 select(tools,'Dataset','split',['holdout','development']);select(tools,'Method','m',methods);select(tools,'Domain','domain',areas)
 btn(tools,'Reset',reset);btn(tools,'JSON',()=>download(false));btn(tools,'CSV',()=>download(true));btn(tools,'Present',()=>scene(0),'active');btn(tools,'Limits',()=>$('limits').showModal())
 if(S.scene>=0){el('b',tour,(S.scene+1)+'/12  '+scenes[S.scene][1]);for(let [l,f] of [['Previous',()=>scene(Math.max(0,S.scene-1))],['Next',()=>scene(S.scene+1)],['Restart',()=>scene(0)],['Fullscreen',()=>document.documentElement.requestFullscreen?.().catch(()=>tour.classList.toggle('fallback'))],['Exit',()=>{if(document.fullscreenElement)document.exitFullscreen();reset()}]])btn(tour,l,f)}
 const all=D[S.split],get=m=>all.find(r=>r.method==m),scope=m=>S.domain=='All'?get(m):get(m).domains[S.domain],x=scope(S.a),y=scope(S.m),u=scope('A3'),ci=D.ci.accuracy,front=D.result.times[0].front
 const rows=m=>D.details[S.split].filter(r=>r.method==m&&(S.domain=='All'||r.domain==S.domain))
 const right=rows(S.m),paired=rows(S.a).map((a,i)=>[a,right[i]]).filter(([a,b])=>a.correct!=null)
 const P=(p,t)=>el('p',p,t),fixed='Locked holdout · all six domains'
 $('scope').textContent=(S.v>=4?fixed:S.split+' / '+S.domain)+'   ·   '+S.m+'   '+D.methods[S.m]
 exportRows=rows(S.m)
 if(S.v==0){
 let tile=el('div',g,null,'tiles wide')
 for(let [t,v,i] of [['Production · A3',pct(u.accuracy),1],[S.m+' · exact decisions',pct(y.accuracy),2],['Automatic precision',pct(y.auto_precision),3],['Automatic coverage',pct(y.coverage),4]]){let b=btn(tile,t,()=>jump(i));el('strong',b,v)}
 let a=card(g,'How much does missing evidence cost?')
 P(a,'60 synthetic architectures  /  360 interfaces  /  6 domains  /  11 configurations including policy variants')
 for(let m of ['A3','A4','A5','A7','A850'])bar(a,m,get(m)&&scope(m).accuracy,1,m=='A3')
 P(a,'100% automatic precision can coexist with low coverage. Check the denominator before comparing methods.')
 let b=card(g,'Primary comparison · locked A5 − A3')
 el('h2',b,'+'+ci.delta.toFixed(2)+' pp');P(b,'95% paired interval '+num(ci.low)+' to '+num(ci.high)+' pp. Four template groups. Zero remains plausible.')
 P(b,'Historical M4B → 36 development designs → 6 family folds → frozen λ = 0 → 24 locked designs.')
 P(b,'M4B accuracy   '+pct(D.history.M4B.A3.accuracy)+' fixed  /  '+pct(D.history.M4B.A5.accuracy)+' normalized. Historical data did not select λ.')
 btn(b,'Inspect decision  →  '+D.result.times[0].state,()=>jump(7),'active')
 let c=card(g,'Latency varies across fresh processes · 50 interfaces',true);P(c,D.perf.find(r=>r.stage=='O0'&&r.size==50).sessions.map(num).join('   /   ')+' ms    •    Same machine. No real-time guarantee.')
 }
 if(S.v==1){
 let a=card(g,'Paired decisions');select(a,'Reference','a',methods)
 for(let k of ['accuracy','auto_precision','coverage','review_rate']){bar(a,S.a+' '+k,x[k],1,true);bar(a,S.m+' '+k,y[k])}
 let b=card(g,'Decision ledger');table(b,['Metric',S.a,S.m,'Δ pp'],keys.map(k=>[k,pct(x[k]),pct(y[k]),x[k]==null||y[k]==null?'—':num(100*(y[k]-x[k]))]))
 P(b,'False pairs '+x.FP+' / '+y.FP+' · locked median ms '+[S.a,S.m].map(m=>num(front.find(z=>z.method==m).median)).join(' / '))
 P(b,'Primary A5 − A3 only, full holdout 95% interval '+num(ci.low)+' to '+num(ci.high)+' pp.')
 let c=card(g,'Open a disagreement',true)
 P(c,['Both correct','Reference only','Selected only','Both wrong'].map((t,j)=>t+' '+paired.filter(([a,b])=>2*!a.correct+!b.correct==j).length).join('   ·   '))
 let z=paired.filter(([a,b])=>a.correct!=b.correct);table(c,['Case','Target',S.a,S.m],z.map(([a,b])=>[a.key+' '+a.interface,a.reference,a.predicted,b.predicted]),j=>openRow(z[j][0]))
 table(c,['Domain',S.a,S.m],areas.slice(1).map(d=>[d,...[S.a,S.m].map(m=>pct(get(m).domains[d].accuracy))]))
 }
 if(S.v==2){
 let a=card(g,'Select a decision',true),list=rows(S.m)
 let choices=[...new Set(list.map(x=>x.key))];if(!choices.includes(S.key))S.key=choices[0]
 list=list.filter(r=>r.key==S.key);if(!list.some(r=>r.interface==S.i))S.i=list[0].interface
 let line=el('div',a,null,'line');select(line,'Architecture','key',choices);select(line,'Interface','i',list.map(x=>x.interface))
 select(line,'Condition • fixed example','example',['original',...Object.keys(D.examples).filter(k=>!k.startsWith('extras')&&!k.startsWith('empty'))])
 let r=S.example=='original'?list.find(r=>r.interface==S.i):D.examples[S.example][S.m]
 if(!r.competitors.some(c=>c.id==S.f))S.f=r.predicted||r.reference||r.competitors[0].id
 select(line,'Function','f',r.competitors.map(c=>c.id))
 let c=r.competitors.find(c=>c.id==S.f),w=[.4,.3,.2,.1],fixed=c.values.reduce((v,x,i)=>v+w[i]*x,0),power=D.grid[S.m]??(S.m=='A6'?0:null)
 P(a,r.key+' / '+r.interface+'   '+r.name+'   →   '+c.id+'   '+c.name+'   ·   '+c.filename+'   ·   target '+(r.acceptable.join('/')||r.kind))
 let b=card(g,'Evidence contributions · '+S.m)
 let names=['Identifier','Protocol','Type','Fields']
 names.forEach((n,j)=>bar(b,n,c.contributions[j],1,false,num))
 table(b,['Feature','Raw','Base w','Evidence'],names.map((n,j)=>[n,num(c.values[j]),(S.m=='A4'?.25:S.m=='A7'?[4/7,0,2/7,1/7][j]:S.m=='A1'?+(j==0):w[j]),!c.mask[j]?'missing':!c.values[j]?'disagrees':'available']))
 let e=card(g,'Assignment reasoning');el('h2',e,num(c.score)+'   /   '+(c.score<.5?'excluded':c.score<.75?'review band':'automatic band'))
 P(e,'Global assignment '+(r.predicted||'none')+' · '+r.status+' · '+r.eligible+' eligible · local margin '+num(r.margin)+' · exclusion loss '+num(r.loss))
 P(e,'Fixed '+num(fixed)+'   ÷   mass '+num(c.mass)+'   =   '+num(c.mass?fixed/c.mass:0)+' normalized')
 P(e,power==null?D.methods[S.m]:'λ = '+power+'   ·   reliability '+num(c.mass**power)+'   ·   normalized × reliability = '+num(c.score))
 P(e,'Missing evidence leaves the denominator. Disagreement stays in it with zero credit. Scores are not probabilities.')
 exportRows=r
 }

 if(S.v==3){
 let a=card(g,'Six fictional domains • all methods',true);select(a,'Metric','metric',['accuracy','f1','auto_precision','coverage','review_rate'])
 let t=table(a,['Domain',...methods],areas.slice(1).map(d=>[d,...methods.map(m=>pct(get(m).domains[d][S.metric]))]))
 Array.from(t.rows).slice(1).forEach(r=>Array.from(r.cells).slice(1).forEach(c=>c.style.background='rgba(0,145,125,'+(parseFloat(c.textContent)||0)/350+')'))
 let values=areas.slice(1).map(d=>[d,get(S.m).domains[d][S.metric]]).filter(x=>x[1]!=null).sort((a,b)=>a[1]-b[1])
 if(values.length)P(a,'High '+values.at(-1)[0]+' • Low '+values[0][0]+' • Spread '+pct(values.at(-1)[1]-values[0][1])+' • Macro '+pct(get(S.m).macro[S.metric].value))
 let b=card(g,'Development • excluded groups');select(b,'Exclude','fold',['family','domain']);let h=D[S.fold];select(b,'Fold','fi',[0,1,2,3,4,5]);let f=h.rows[S.fi]
 P(b,f.group+'   ·   '+f.training+' train / '+f.architectures+' excluded   ·   λ '+f.power)
 bar(b,'Excluded',f.accuracy);bar(b,'Production',f.accuracy-f.delta,1,true)
 P(b,'Mean '+pct(h.mean)+' · worst '+pct(h.worst)+' · selection '+JSON.stringify(h.choices))
 let c=card(g,'Transfer limits');P(c,'No locked family participates in tuning. Excluding a domain tests vocabulary transfer across shared development templates. Only the family folds exclude structural designs.')
 table(c,['Domain','Application'],['Automotive','Industrial','Energy','Environment','Consumer IoT','Agriculture'].map((x,j)=>[areas[j+1],x]))
 exportRows=h
 }
 if(S.v==4){
 let a=card(g,'Progressive removal • five nested patterns',true)
 let labels=[0,10,25,50,75,100],j=labels.indexOf(+S.level),v=D.curve[S.m][j],line=el('div',a,null,'line')
 for(let level of labels)btn(line,level+'%',()=>{S.level=level;S.condition='nested';render()},level==S.level?'active':'')
 select(line,'Intervention','condition',['nested','protocol','data_type','fields','conflict protocol','conflict type','conflict fields','strong name conflict','weak name agreement'])
 let id=S.condition+(S.condition=='nested'?S.level:'0'),ex=D.examples[id],r=ex[S.m]
 let chosen=S.condition=='nested'?v:D.stress.rows.find(x=>x.method==S.m&&x.condition==S.condition)
 P(a,'Accuracy '+pct(chosen.accuracy)+' · '+(S.condition=='nested'?'actual removal '+pct(v.removed):S.condition)+' · target mass '+num(chosen.mass)+' · new incorrect links '+num(chosen.introduced))
 for(let k of ['accuracy','auto_precision','coverage','review_rate']){
 let b=card(g,k.replace('_',' ')+'   /   % removed')
 plot(b,['A3',S.m].map(m=>[m,D.curve[m].map(x=>x[k])]),labels)}
 let c=card(g,'Pattern 1 • '+r.key+' '+r.name,true)
 let target=q=>q.competitors.find(z=>z.id==q.reference)
 table(c,['Input','Assigned','Status','Target contributions','Remaining metadata'],[D.examples.nested0[S.m],ex.A3,r].map((q,i)=>[[S.m+' intact','A3 intervention',S.m+' intervention'][i],q.predicted,q.status,target(q)?.contributions.map(num).join(' / '),[q.metadata.protocol,q.metadata.data_type||'—',...q.metadata.fields].join(' · ')]))
 btn(c,'Open calculation',()=>{S.example=id;S.f=r.reference;jump(2)})
 P(c,'Eligibility starts at 0.50. Below 0.75, links require review. Assignment competition can displace a local best.')
 exportRows={chosen,ex}
 }
 if(S.v==5){
 let a=card(g,'A3 versus frozen A5 · locked examples',true)
 const tests={'All':r=>true,'incorrect association':r=>!r.correct&&r.predicted,'missed intended':r=>r.reference&&!r.correct,'unmatched':r=>!r.predicted,'ambiguous':r=>r.kind=='multiple','low evidence':r=>r.competitors.some(c=>c.mass<.75&&c.id==r.reference),'known disagreement':r=>r.competitors.some(c=>c.id==r.reference&&c.values.some((v,j)=>!v&&c.mask[j])),'competition':r=>r.eligible>1,'assignment conflict':r=>r.displacement||(!r.predicted&&r.eligible),'parser limitation':r=>r.reference=='PARSE_MISS'}
 select(a,'Diagnostic','error',[...Object.keys(tests),'improvement','regression','both wrong','unscored'])
 let records=D.errors.filter(x=>tests[S.error]?tests[S.error](x.production)||tests[S.error](x.candidate):x.state==S.error)
 P(a,records.length+' records   ·   select an ID to inspect all competitors. Descriptive signals, not proven causes.')
 table(a,['Open','Expected','A3','A5','Outcome','Signals'],records.map(x=>[x.key+' '+x.interface,x.candidate.reference,x.production.predicted,x.candidate.predicted,x.state,x.reasons.join(' · ')]),i=>{S.m='A5';S.split='holdout';openRow(records[i].candidate)})
 let b=card(g,'Distractor ratio vs accuracy'),z=D.stress.rows.filter(r=>r.condition=='extras'&&r.method==S.m)
 plot(b,[[S.m,z.map(r=>r.accuracy)]],z.map(r=>r.level+'%'))
 table(b,['Added','Functions','Links kept','Precision','Coverage'],z.map(r=>[r.level+'%',r.candidates,r.retained,pct(r.auto_precision),pct(r.coverage)]))
 let c=card(g,'Development • review margin');table(c,['Method','Margin','Review','Auto P','Auto coverage'],D.margins.map(r=>[r.method,r.gap,pct(r.review_rate),pct(r.auto_precision),pct(r.coverage)]))
 for(let state of ['improvement','regression','both wrong','unscored'])bar(c,state,D.pairs[state]||0,D.errors.length,false,String)
 exportRows=records
 }
 if(S.v==6){
 let a=card(g,'End-to-end latency · ms',true),line=el('div',a,null,'line')
 select(line,'Interfaces','size',[1,2,5,10,25,50]);select(line,'Session','session',['All',0,1,2,3,4])
 let v=D.perf.filter(r=>r.size==S.size&&['O0','O1'].includes(r.stage))
 table(a,['Run','n','Min','Median','p95','Max','Relative MAD','CPU','Between SD'],v.map(r=>[r.stage,r.n,...[r.minimum,r.median,r.p95,r.maximum].map(num),pct(r.rmad),num(r.cpu),num(r.between.sd)]))
 P(a,'Pooled O0 production vs O1 local reuse • '+num(v[0].median/v[1].median)+'× • semantic parity passed. Historical 50-interface medians '+D.coverage.historical.map(num).join(' / ')+'. Cause unresolved.')
 let b=card(g,'Trial timeline • '+S.session),sub=D.samples.filter(r=>r.size==S.size&&(S.session=='All'||r.session==S.session))
 let data=v.map(x=>[x.stage,sub.filter(r=>r.stage==x.stage).map(r=>r.ns/1e6)])
 plot(b,data,data[0][1].map((_,j)=>j%Math.max(1,data[0][1].length/6)==0?j+1:''),num)
 let c=card(g,'Session medians • same computer');plot(c,v.map(x=>[x.stage,x.sessions]),[0,1,2,3,4],num)
 let e=card(g,'Workload scaling');plot(e,v.map(x=>[x.stage,D.perf.filter(z=>z.stage==x.stage).map(r=>r.median)]),[1,2,5,10,25,50],num)
 let f=card(g,'Profile • cumulative ms, overlapping');for(let z of D.profile.slice(0,10))bar(f,z.fn.split(':').at(-1),+z.cumulative_ms,+D.profile[0].cumulative_ms,false,num)
 P(f,D.env.os+' · Python '+D.env.python+' · '+D.env.cpu+' · '+D.env.logical+' logical CPUs')
 exportRows=sub
 }
 if(S.v==7){
 let a=card(g,'Matching cost (ms) × locked accuracy'),ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');a.append(svg);svg.setAttribute('viewBox','0 0 500 225')
 let max=Math.max(...front.map(r=>r.median)),lx=r=>50+410*r.median/max,ly=r=>190-165*r.accuracy
 function dot(tag,attrs,label){let n=document.createElementNS(ns,tag);svg.append(n);for(let k in attrs)n.setAttribute(k,attrs[k]);if(label)n.textContent=label;return n}
 for(let t of [0,.5,1]){dot('text',{x:0,y:194-t*165},100*t+'%');dot('line',{x1:50,x2:480,y1:190-t*165,y2:190-t*165,stroke:'#cee0eb'});dot('text',{x:38+t*410,y:212},num(t*max))}
 let path=front.filter(r=>r.front).sort((a,b)=>a.median-b.median)
 dot('polyline',{points:path.map(r=>lx(r)+','+ly(r)).join(' '),fill:'none',stroke:'#087166','stroke-width':2})
 front.forEach(r=>{let c=dot('circle',{cx:lx(r),cy:ly(r),r:4+getLocked(r.method).review_rate*6,fill:r.front?'#008574':'#305abe',opacity:.76});el('title',c,r.method+' '+num(r.median)+' ms '+pct(r.accuracy))})
 function getLocked(m){return D.holdout.find(x=>x.method==m)}
 P(a,'Teal frontier '+path.map(r=>r.method).join(' • ')+'   /   larger radius = more review')
 table(a,['Method','Accuracy','Auto P','Median ms','p95','Robust area'],front.map(r=>[r.method,pct(r.accuracy),pct(getLocked(r.method).auto_precision),num(r.median),num(r.p95),num(D.stress.areas[r.method])]))
 let b=card(g,'Engineering decision · A5')
 let top=(f)=>front.filter(r=>f(r)===Math.max(...front.map(f))).map(r=>r.method).join(', ')
 P(b,'Best accuracy '+top(r=>r.accuracy)+' · lowest cost '+top(r=>-r.median)+' · highest degradation area '+top(r=>D.stress.areas[r.method]))
 P(b,'Top automatic precision (ties) '+top(r=>getLocked(r.method).auto_precision??-1)+'. Check coverage before interpreting a tie.')
 el('h3',b,D.result.times[0].state);P(b,'Keep production A3. A5 changes contract weighting. Review independently before adoption.')
 Object.entries(D.result.times[0].gates).forEach(([k,v],i)=>btn(b,(v?'✓ ':'! ')+k,()=>jump([1,1,4,3,6,1][i]),'check'))
 btn(b,'Review wrong automatic decisions under conflict →',()=>{S.condition='conflict protocol';S.m='A5';jump(4)})
 P(b,'Optimization • '+num(D.result.speed)+'× median workload speedup. Outputs matched. Small workloads can slow down.')
 P(b,'99 / 130 reviews tested • 92 / 99 source-linked • 7 absent • 31 intentional review-only.')
 table(card(g,'Historical coverage register',true),['Scenario','Interface','Review','Case','Reason'],D.coverage.gaps.map(x=>[x.scenario,x.interface,x.review,x.case,x.reason]))
 exportRows=D.result
 }
}
document.onkeydown=e=>{if(e.target.tagName=='SELECT'||$('limits').open)return
 if(e.key=='Escape')reset()
 if(['ArrowRight','ArrowLeft'].includes(e.key)){let n=e.key=='ArrowRight'?1:-1;S.scene>=0?scene(Math.max(0,S.scene+n)):jump((8+S.v+n)%8)}}
$('close').onclick=()=>$('limits').close()
reset()
