"""Build paginated reports from executed artifacts with external Edge."""
import sys,json,html
from pathlib import Path
from playwright.sync_api import sync_playwright
# Keep standalone rendering independent from the project environment.

def render(d):
    read=lambda n:json.loads((d/n).read_bytes())
    r=read('research_summary.json')
    o=d/'reports'
    o.mkdir(exist_ok=True)
    def write(name,body):
        (o/('ThreatForge_M9A_'+name+'.md')).write_text(body,encoding='utf8')
    def pct(v):return 'N/A' if v==None else f'{100*v:.2f}%'
    locked={v['method']:v for v in r['holdout']}
    a,b=locked['A3'],locked[r['selected']]
    ci=r['ci']['accuracy']
    t=r['result']['times'][0]
    s=r['result']['optimization']
    pages=[]
    profile=lambda suffix:next(q for q in r['profile'] if q['fn'].endswith(':'+suffix))
    fronts=' / '.join(', '.join(x['method'] for x in run['front'] if x['front']) for run in r['result']['times'])
    def page(title,*blocks):pages.append((title,blocks))
    page('What changes when metadata disappears?',
        'Abstract. We compared 11 decision configurations on generated architecture and source pairs. The development-selected configuration was available normalization (A5, λ = 0). Against production it recovered 18 decisions on the locked split. Only four independent template groups were available. The interval includes zero.',
        'Question. Can we preserve correct decisions when metadata is incomplete without trading away automatic precision? A second question asks whether reusing normalized names reduces pipeline cost without changing outputs.',
        [['Locked decisions','Correct','Accuracy','Auto precision','Auto coverage','Review']]+[[x['method'],str(x['correct'])+'/'+str(x['N']),pct(x['accuracy']),pct(x['auto_precision']),pct(x['coverage']),pct(x['review_rate'])] for x in [a,b,locked['A7']]],
        'Accuracy difference %.2f pp. Paired 95%% interval %.2f to %.2f pp. The estimate describes synthetic families only.'%(ci['delta'],ci['low'],ci['high']),
        [('A3 coverage',a['coverage']),('A5 coverage',b['coverage']),('A7 coverage',locked['A7']['coverage'])],
        f"On 50 interfaces, median pipeline time was {s[-1]['baseline']:.2f} ms before and {s[-1]['optimized']:.2f} ms with local reuse. Slower workloads (interface counts) {[v['size'] for v in s if v['speed']<1]}.",
        'Decision. Keep production unchanged. Review normalization and local caching separately. A7 matched A5 accuracy with fewer false pairs, but covered fewer automatic decisions. Controlled contradictions still caused wrong automatic links.',
        'Scope. Offline synthetic metadata only. No human annotations, physical systems or external industrial data. Parent 968c493, uncommitted M9A research files. No production change.')
    page('Design and evidence boundaries',
        'Architecture. Tree-sitter reads inert definitions. T3 associates interfaces and builds design reviews and cases. T4 compares fictional observations with expected policy values. Shared validators guard both boundaries. A source association is optional even when a result is required.',
        'Historical replication. The frozen loaders check old hashes. Historical benchmarks informed this question and are not new test data.',
        [['Prior set','Fixed','Equal','Available','Guarded','No protocol']]+[[k]+[pct(v[m]['accuracy']) for m in ['A3','A4','A5','A6','A7']] for k,v in r['history'].items()],
        'Generation. Six vocabulary sets cover automotive, industrial, energy, environment, consumer and agricultural contexts. Each has ten different graph and naming templates. Development uses star, chain, dual bus, fan-in, ring and parallel twins. Locked evaluation uses tree, collectors, redundant channels and partial mesh.',
        'References. Each signal gives rise to an interface and independently formatted declaration. Before matching we store filename, line and symbol. We shuffle declarations and sample opaque IDs. Only parser output and shared interfaces reach the scorer. No match score defines a target.',
        [['Split','Designs','Interfaces','Functions','Scored','Multiple','Insufficient'],['Development',36,216,228,204,6,6],['Locked',24,144,150,132,6,6]],
        'All 378 definitions resolved. Multiple acceptable targets and insufficient cases are retained outside the exact denominator. A5 picked an acceptable alternative in all six locked multiple cases. No inference of safety follows.',
        'Audit. Maximum set Jaccard overlap of lowercased function and interface names %.3f against other fresh and historical designs. No pair reached 0.8. This lexical screen cannot exclude shared generation bias.'%read('data/duplicate_audit.json')['maximum'][0])
    page('What the weights mean',
        'Production uses a normalized RapidFuzz name ratio, exact known protocol, exact known type and field Jaccard. Name splitting recognizes case changes. Protocol inference needs one unambiguous supported token. Blank fields and UNKNOWN categorical metadata add zero.',
        'A3 = 0.40 name + 0.30 protocol + 0.20 type + 0.10 fields. Round to four decimals. Sorted IDs feed Munkres with score units of 0.0001. Eligible edges begin at 0.50. Each row has a zero-benefit dummy. Maximize total eligible benefit. At 0.75 links become automatic. Ties follow solver traversal, not semantic certainty.',
        'Let a be 1 only for evidence present on both sides. C = Σ wᵢ aᵢ. S = Σ wᵢ aᵢ sᵢ / C. AEM = S × C^λ for C > 0, else zero. Known conflicts keep weight but lose credit. For name alone with perfect similarity, C = 0.4, so λ = 0 gives 1 and λ = 1 gives 0.4.',
        'The endpoint λ = 0 reproduces M4C M1. λ = 1 reproduces fixed weights under the common missing semantics. Complete evidence makes every λ identical. A6 is M2, the same normalized score with a review guard for fewer than two active attributes. A1, A4 and A7 reproduce earlier name-only, equal and renormalized ablations. No novelty claim.',
        [['Method','Configuration']]+list(map(list,r['methods'].items())))
    page('Selection and generalization',
        'Selection used development only. Equal family accuracy, pooled automatic precision, wrong automatic count, family dispersion, endpoint simplicity and grid order break ties at 12 decimals. λ = 0, 0.25 and 0.5 tied on the first four. The endpoint won. The frozen candidate was loaded prior to holdout scoring.',
        [['Omitted group','Train','Test','λ','Accuracy','Delta pp']]+[[x['group'],x['training'],x['architectures'],x['power'],pct(x['accuracy']),round(x['delta']*100,2)] for field in ['family','domain'] for x in r[field]['rows']],
        'Each outer fold selects only on remaining development designs. Fixed methods have no fit. Family exclusion estimates transfer to unseen structures. Domain exclusion changes vocabulary but shares templates. Both selected λ = 0 in six of six folds.',
        [['Locked domain','A3','A5','A5 F1','Auto P','Auto coverage']]+[[k,pct(a['domains'][k]['accuracy'])]+[pct(v[q]) for q in ['accuracy','f1','auto_precision','coverage']] for k,v in b['domains'].items()],
        'D02 was strongest and D06 weakest for A5. Domain spread was 13.64 pp. Equal scored domain sizes make macro and micro accuracy coincide. Only two of four locked templates improved.')
    page('Locked decisions and uncertainty',
        [['Method','TP','FP','FN','TN','Accuracy','F1','Auto','Review','Exact designs']]+[[k,v['TP'],v['FP'],v['FN'],v['TN'],pct(v['accuracy']),pct(v['f1']),v['automatic'],v['reviews'],v['exact']] for k,v in locked.items()],
        'Accuracy = (TP + TN) / N. Precision = TP / (TP + FP). Recall = TP / (TP + FN). F1 = 2TP / (2TP + FP + FN). A wrong non-null pair may cost both FP and FN. Exact designs require every scored decision correct. Automatic precision uses correct automatic / automatic. Review, abstention and coverage divide by N. Undefined ratios remain null.',
        'Uncertainty. We sampled four whole paired template groups with replacement 10,000 times, seed 7330. The interval uses empirical 2.5th and 97.5th percentiles. Exact sign flips of family count differences give p = 0.50 under exchangeability. Only A5 against A3 was primary.',
        [['Delta in pp','Observed','Low','High','Defined draws']]+[[k,round(v['delta'],2),round(v['low'],2),round(v['high'],2),v['valid']] for k,v in r['ci'].items()],
        'Some resamples contain no automatic production suggestions. They have no defined precision difference. Synthetic clusters are few, so these intervals are coarse. Secondary comparisons are exploratory.',
        'Both correct 105, A5 only 18, A3 only 0, both incorrect 9. D01T07 I578 recovered from subthreshold sparse evidence. D01T08 I694 remained below threshold with a weak name and conflicting protocol. These are diagnostic signals, not established causes.')
    page('Removal, conflict and competition',
        'Five patterns remove nested fractions of present interface protocol, type and field-list slots using UNKNOWN, null and empty lists. IDs and latent targets remain fixed. Removed evidence can make a target unknowable. Counts describe retention of construction identity. Feature ties are flagged as collisions.',
        [['Removed','A3','A5','A5 auto P','Coverage','Review','Mass']]+[[pct(y['removed']),pct(x['accuracy'])]+[pct(y[k]) for k in ['accuracy','auto_precision','coverage','review_rate','mass']] for x,y in zip(r['curve']['A3'],r['curve']['A5'])],
        'Trapezoidal accuracy area over actual removed fractions averaged over five patterns. A descriptive stability measure, not ROC area.',
        [(k,r['stress']['areas'][k]) for k in ['A3','A5','A7','A850']],
        [['Condition','A5 accuracy','Wrong auto','To review','To null']]+[[v['condition'],pct(v['accuracy']),v['wrong_auto'],v['to_review'],v['to_null']] for v in r['stress']['rows'] if v['method']=='A5' and v['condition'] in ['protocol','fields','data_type','conflict protocol','conflict type','conflict fields','weak name agreement','strong name conflict']],
        'Normalization helps when a protocol is absent. Contradiction retains its denominator and can change the ranking. Removing fields produced two wrong automatic suggestions. Recheck before trusting high normalized scores.')
    page('Ambiguity and coverage',
        'Challenge sets include similar symbols, duplicates, plural and abbreviated names, competing source files and a header prototype. A declaration is not a definition. The empty-source counterfactual retains latent references to measure end-to-end misses.',
        [['Added target','Total functions','Accuracy','Correct links kept','Stable choices']]+[[str(v['level'])+'%',v['candidates'],pct(v['accuracy']),v['retained'],v['stable']] for v in r['stress']['rows'] if v['method']=='A5' and v['condition']=='extras'],
        'A5 had 71 rows with multiple eligible candidates and eight zero-loss exclusions, compared with 29 and eight for A3. A local margin is the best eligible score minus the next. Exclusion loss recomputes the entire optimum after forbidding the selected pair. A zero loss signals another equally valuable solution.',
        'Development only. Routing automatic A5 links with local margins up to 0.15 to review lowered automatic coverage from 83.33% to 78.43%. Neither policy had observed automatic errors there. Evidence for extra review is insufficient.',
        'M8 replication. All 17 scenario Plans and duration-normalized Results matched. All 99 results retain required links. 237 applicable transformations passed with 18 inapplicable. Source availability is a different question.',
        'S07 omitted the screen definition (K6). S13 supplied no sources (K1–K6). No declaration establishes a recovery. 92/99 results link to functions. The 31 review-only items cover audit trail or debug permissions outside the v1 case kinds. 99/130 design reviews have cases. Preserve the gaps and flag missing inputs upstream.')
    page('Stability and local optimization',
        'Python 3.12.10, Windows, one host. Five new processes, randomized workload order. First call and three paired warm-ups separate. Each size has 30 interleaved pairs per process with timed wall and CPU clocks. 900 O0 plus 900 O1. No trimming. Nearest-rank p90 and p95. Individual stage timings overlap.',
        [['Interfaces','O0 median','O1 median','O0 p95','O1 p95','Speedup']]+[[x['size']]+[round(x[k],3) for k in ['baseline','optimized','p95','fast95','speed']] for x in s],
        'Milliseconds per public pipeline. O0 medians by session at 50 interfaces. Historical M8 values were 71.852, 153.299 and 222.424 ms. Scheduler, power and load were not controlled. The reason for the shift remains unresolved.',
        [('Session '+str(i),x/250) for i,x in enumerate(next(z for z in r['perf'] if z['stage']=='O0' and z['size']==50)['sessions'])],
        'Bars use a 250 ms scale. Normal process startup includes imports. CPU measurements are coarse for short calls. Raw data include collection counters, trial order and first calls. Directly timed public pipeline excludes extraction, persistence, network and UI.',
        f"Separate cProfile run on 50 interfaces. Matrix construction took {float(profile('similarity_matrix')['cumulative_ms']):.1f} ms cumulative. Normalization ran {profile('normalize_name')['calls']} times for {float(profile('normalize_name')['cumulative_ms']):.1f} ms cumulative. Do not sum nested times. See profile.csv for self time and calls. Serialization was profiled separately from timed trials.",
        'O1 uses a 4096-entry per-call cache in an isolated single-threaded process. Extra lookup and setup hurt small workloads. No memory savings claimed. Exact Plans and semantic Results matched historical, fresh, intervention, M8 and scale inputs. Only measured durations were excluded. A production patch should use explicit local preprocessing, not monkeypatching.')
    page('What merits another review?',
        'Matching only. Ten shuffled trials per design and method. The frontier maximizes accuracy while minimizing median latency. Automatic precision and review are listed separately. Code paths differ in Python bookkeeping, so this measures implementation cost.',
        [['Method','Median ms','p95 ms','Accuracy','Frontier','Review']]+[[x['method'],round(x['median'],4),round(x['p95'],4),pct(x['accuracy']),'yes' if x['front'] else 'no',pct(locked[x['method']]['review_rate'])] for x in t['front']],
        f"Frontiers (first / repeat) {fronts}. Timing can change frontier membership. A5 cost {t['ratio']:.2f} times A3 in run one. Gate decision {t['state']}. The interval touches zero. A7 matched A5 accuracy and had zero false pairs, but only 39 automatic decisions versus 84. A6 reduces automatic exposure.",
        'Engineering decision. Retain v1. Adopting A5 changes missing evidence from zero credit under fixed weights to active-weight renormalization. That requires a contract revision, team review and new independent evidence. Consider a separate optimization review for larger inputs. No threshold or policy change.',
        'Threats to validity. Synthetic vocabulary, repeated templates and generated labels can favor name matching. Domain folds share structure. Only one host and no field validation. Future work should broaden independent templates, isolate host effects and test reviewed integration.',
        'Reproduce with the packaged README from ThreatForge. Protocol 9A.1 and frozen references are under data. Compare first and repeat using manifests/reproduction.json. Clocks and rendering are intentionally excluded.')
    def markdown(page):
        title,blocks=page
        def fmt(v):
            if isinstance(v,str):return v
            if isinstance(v[0],tuple):return chr(10).join(f'- {k} {pct(x)} of scale' for k,x in v)
            return chr(10).join('| '+' | '.join(map(str,row))+' |' for row in [v[0],['---']*len(v[0]),*v[1:]])
        return '## '+title+'\n\n'+'\n\n'.join(map(fmt,blocks))
    write('Research_Report','# ThreatForge • M9A\n\n'+'\n\n'.join(map(markdown,pages)))
    write('Overview',markdown(pages[0]))
    write('Algorithm_Recommendation',markdown(pages[-1]))
    write('Performance_Analysis',markdown(pages[-2]))
    def block(v):
        if isinstance(v,str):return '<p>'+html.escape(v)+'</p>'
        if isinstance(v[0],tuple):return ''.join(f'<div class="bar">{k}<i style="width:{x*65}%"></i>{pct(x)}</div>' for k,x in v)
        return '<table>'+''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in row)+'</tr>' for row in v)+'</table>'
    css="""@page{size:A4;margin:0}body{margin:0;font:16px/1.42 'Segoe UI';color:#15304a}article{box-sizing:border-box;padding:15mm 16mm;height:296mm;position:relative;break-after:page}article:last-child{break-after:auto}header,footer{color:#057168;font-weight:600;letter-spacing:1px}header{border-top:7px solid;padding-top:14px}h1{font-size:29px;margin:19px 0}table{border-collapse:collapse;width:100%;font-size:14px}td{padding:5px;border-bottom:1px solid #c4d5de}tr:first-child{font-weight:bold;background:#e1f3f2}.bar{display:flex;align-items:center;gap:14px;font-weight:bold;margin:6px 0}i{background:#078377;height:13px}footer{position:absolute;bottom:11mm;font-size:12px}"""
    with sync_playwright() as w:
        browser=w.chromium.launch(channel='msedge',headless=True)
        p=browser.new_page(offline=True)
        for name,parts in [('Overview',pages[:1]),('Research_Report',pages)]:
            p.set_content('<style>'+css+'</style>'+''.join(f'<article><header>THREATFORGE   /   RESEARCH   +   M9A     •     PID 07300</header><h1>{title}</h1><main>'+''.join(map(block,blocks))+f'</main><footer>L&amp;T TECHgium     /     FICTIONAL DATA ONLY                                      {i+1:02}</footer></article>' for i,(title,blocks) in enumerate(parts)))
            gaps=p.evaluate("""Array.from(document.querySelectorAll('article'),a=>{let m=a.querySelector('main');while(m.getBoundingClientRect().bottom>a.querySelector('footer').getBoundingClientRect().top-12 && parseFloat(getComputedStyle(m).fontSize)>14)m.style.fontSize=parseFloat(getComputedStyle(m).fontSize)-.5+'px';return a.querySelector('footer').getBoundingClientRect().top-m.getBoundingClientRect().bottom})""")
            print(name,gaps)
            assert min(gaps)>0
            p.pdf(path=str(o/('ThreatForge_M9A_'+name+'.pdf')),prefer_css_page_size=True,print_background=True)
        browser.close()
if __name__=='__main__':render(Path(sys.argv[1]))
