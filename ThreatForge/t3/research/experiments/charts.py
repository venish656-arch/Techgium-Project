"""Render M4C from artifacts alone. No project environment required."""
import csv
import json
import sys
import textwrap
from pathlib import Path
from statistics import mean
from importlib.metadata import version

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

navy,blue,teal,amber,grey = "#102A43","#2563EB","#0F766E","#B45309","#64748B"
colors = [grey,amber,blue,teal]
names = ["Exact","Fuzzy","Greedy","Hungarian"]
plt.rcParams.update({"font.size":13,"text.color":navy,"axes.labelcolor":navy,
    "axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#CBD5E1",
    "xtick.color":navy,"ytick.color":navy,"axes.axisbelow":True,"legend.frameon":False,
    "axes.titlelocation":"left","axes.titleweight":"bold","pdf.fonttype":42,
    "svg.fonttype":"none","axes.titlepad":14})


def read(root,name):
    with (root/"data"/(name+".csv")).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def col(rows,key,factor=1):
    return [factor*float(r[key]) if r[key] else float("nan") for r in rows]


def page(title,sub,number):
    fig = plt.figure(figsize=(14,8))
    fig.text(.055,.935,"THREATFORGE     /     RESEARCH     /     "+number,
             color=teal,weight="bold",size=12)
    fig.text(.055,.855,title,weight="bold",size=25)
    fig.text(.055,.797,sub,color=grey,size=14)
    fig.text(.055,.035,"PID 07300     /     Controlled synthetic evaluation     /     Codex-authored examples",
             color=grey,size=11)
    return fig


def axis(fig,rect=(.095,.15,.86,.56)):
    ax = fig.add_axes(rect)
    ax.grid(axis="y",color="#E2E8F0")
    return ax


def comparison(ax,rows,small=False):
    keys = ["accuracy","precision","recall","f1"]
    for k,r in enumerate(rows):
        vals = [float(r[key])*100 for key in keys]
        bars = ax.bar([x+(k-1.5)*.205 for x in range(4)],vals,.19,
                      color=colors[k],label=names[k],hatch=["","//","..",""][k],edgecolor="white")
        for bar,v in zip(bars,vals):
            ax.text(bar.get_x()+bar.get_width()/2,v-2,f"{v:.0f}" if small else f"{v:.1f}",
                    ha="center",va="top",color="white",weight="bold",fontsize=9 if small else 11,
                    bbox=dict(facecolor=colors[k],edgecolor="none",pad=.5))
    ax.set(ylim=(0,100),xticks=range(4),xticklabels=["Accuracy","Precision","Recall","F1"])
    ax.set_ylabel("Percent")
    ax.legend(loc="lower center",bbox_to_anchor=(.5,1.01),ncol=4,fontsize=10 if small else 12)


def heat(ax,rows,small=False):
    mat = [[next(float(r["accuracy"])*100 for r in rows if r["scenario"]==f"D{j}"
                 and r["algorithm"]==f"A{k}") for k in range(1,5)] for j in range(1,7)]
    ax.grid(False)
    im = ax.imshow(mat,cmap="Blues",vmin=0,vmax=100,aspect="auto")
    ax.set_xticks(range(4),names,fontsize=10 if small else 14)
    ax.set_yticks(range(6),["D1  Exact","D2  Format","D3  Rename","D4  Missing","D5  Ambiguous","D6  Nulls"],
                  fontsize=11 if small else 14)
    for j,row in enumerate(mat):
        for k,v in enumerate(row):
            ax.text(k,j,f"{v:.0f}%",ha="center",va="center",weight="bold",
                    color="white" if v>=60 else navy)
    if not small:
        ax.figure.colorbar(im,ax=ax,label="Decision accuracy (%)")


def lines(ax,x,series):
    for j,(label,ys) in enumerate(series):
        ax.plot(x,ys,["o-","s--","^:"][j],color=[blue,amber,teal][j],
                lw=2.6,ms=7,label=label)
    ax.legend(loc="upper center",bbox_to_anchor=(.5,-.18),ncol=3,fontsize=11)


def make(root):
    charts,reports,man = root/"charts",root/"reports",root/"manifests"
    load = lambda key: read(root,key)
    summary = json.loads((man/"experiment_summary.json").read_text())
    overall,sc = load("overall_metrics"),load("scenario_metrics")
    a = overall[-1]
    pct = lambda r,k: f"{float(r[k]):.2%}"
    subtitle = f"{a['N']} interfaces across {summary['adapter_agreements']} architectures   /   Suggestions include provisional links"
    book = "ThreatForge_M4C_Research_Report"
    pdf = PdfPages(reports/(book+".pdf"))
    md = ["# ThreatForge M4C • Experimental evaluation",subtitle]
    def export(fig,key,note):
        fig.savefig(charts/(key+".png"),dpi=300)
        fig.savefig(charts/(key+".svg"))
        pdf.savefig(fig)
        md.extend(["## "+fig.texts[1].get_text(),note,f"![{key}](../charts/{key}.png)"])
        plt.close(fig)

    fig = page("Interface-to-function matching",subtitle,"01")
    comparison(axis(fig),overall)
    export(fig,"01_algorithm_comparison"," / ".join(
        f"{n} accuracy {pct(r,'accuracy')}, F1 {pct(r,'f1')}" for n,r in zip(names,overall)))
    fig = page("Decision accuracy by scenario","Each row contains 20 interfaces. Correct null decisions count toward accuracy.","02")
    heat(axis(fig,(.21,.15,.75,.58)),sc)
    export(fig,"02_scenario_accuracy_heatmap","Formatting and metadata availability change the relative ranking of the methods.")

    ab = load("ablation_results")
    fig = page("Feature removal and alternative subsets",
               f"Production accuracy {pct(a,'accuracy')}   /   Positive values favor production. Remaining weights sum to one.","03")
    ax = axis(fig,(.25,.17,.68,.55))
    vals = col(ab[1:],"accuracy_effect_pp")
    ax.grid(False)
    ax.barh(range(8),vals,color=[blue if x>=0 else teal for x in vals],height=.57)
    ax.set_yticks(range(8),["E1  No name","E2  No protocol","E3  No type","E4  No fields",
                          "E5  Name only","E6  Equal weights","E7  Name + protocol","E8  No fields (repeat)"])
    ax.invert_yaxis()
    ax.axvline(0,color=navy,lw=1.2)
    ax.set_xlim(min(vals)-2.8,max(vals)+2.8)
    ax.set_xlabel("Baseline minus variant accuracy (percentage points)")
    for j,v in enumerate(vals):
        ax.text(v+(.2 if v>=0 else -.2),j,f"{v:+.2f}",ha="left" if v>=0 else "right",va="center")
    export(fig,"03_feature_ablation",f"Removing protocol gave {pct(ab[2],'accuracy')} accuracy. Renormalization changes other weights too.")
    w = load("weight_sensitivity")
    fig = page("Sensitivity to the feature weights","W0 is production. Each configuration uses the same one-to-one solver.","04")
    ax = axis(fig,(.23,.13,.71,.55))
    for j,k in enumerate(["accuracy","f1"]):
        vals = col(w,k,100)
        bars = ax.barh([x+j*.35 for x in range(8)],vals,.33,color=[blue,teal][j],label=["Accuracy","F1"][j])
        ax.bar_label(bars,fmt="%.2f",padding=4,fontsize=10)
    ax.set_yticks([i+.175 for i in range(8)],["W0  Production","W1  Equal","W2  Name","W3  Protocol","W4  Type",
                                            "W5  Fields","W6  Name + protocol","W7  Metadata"])
    ax.set(xlim=(0,104),xlabel="Percent")
    ax.invert_yaxis()
    ax.legend(loc="lower left",bbox_to_anchor=(0,1),ncol=2)
    export(fig,"04_weight_sensitivity",f"Accuracy ranged from {min(col(w,'accuracy')):.2%} to {max(col(w,'accuracy')):.2%}. No configuration was promoted.")

    removal = load("metadata_removal_results")
    fig = page("What happens when metadata disappears?",
               "D1, D2 and D6   /   60 interfaces, five shared masks per level. M1 and M2 make identical suggestions.","05")
    for j,(key,title) in enumerate([("recall","Pair recall (%)"),("FP","Mean incorrect suggestions")]):
        ax = axis(fig,(.075+j*.49,.25,.394,.42))
        levels = sorted(set(col(removal,"level")))
        series = []
        for method in ("M0","M1","M2"):
            vals = [mean(float(r[key]) for r in removal if r["strategy"]==method and float(r["level"])==x)
                    for x in levels]
            series.append((method,[y*(100 if j==0 else 1) for y in vals]))
        lines(ax,[100*x for x in levels],series)
        ax.lines[2].set_markerfacecolor("none")
        ax.lines[2].set_markersize(12)
        ax.set(title=title,xlabel="Optional metadata removed (%)",xticks=[0,25,50,75,100])
        ax.set_ylim(bottom=-.04 if j else -2)
    fig.text(.12,.095,"M0   Fixed weights                 M1   Available evidence                 M2   Single-feature links require review",size=12)
    export(fig,"05_missing_metadata","Normalization can recover links and increase false suggestions. M2 changes acceptance only.")
    el,au = load("eligibility_threshold_results"),load("automatic_threshold_results")
    fig = page("Eligibility and automatic acceptance","Dashed vertical rules mark production. Assignment is fixed in the right panel.","06")
    for j,(rows,keys,labels,base) in enumerate([
        (el,["precision","recall","f1"],["Precision","Recall","F1"],.5),
        (au,["coverage","auto_precision","review_rate"],["Coverage","Auto precision","Review"],.75)]):
        ax = axis(fig,(.075+j*.49,.25,.39,.43))
        lines(ax,col(rows,"threshold"),[(label,col(rows,key,100)) for key,label in zip(keys,labels)])
        ax.axvline(base,color=navy,ls="--",lw=1.3)
        ax.set(xlabel=["Eligibility threshold","Automatic threshold"][j],ylabel="Percent",
               title=["Recompute assignment","Reclassify selected pairs"][j])
    export(fig,"06_threshold_sensitivity",f"At eligibility 0.30 there were {el[0]['eligible']} eligible pairs versus {el[4]['eligible']} at 0.50.")
    fig = page("Automatic precision versus coverage","Discrete measured thresholds. Coincident operating points are shown once.","07")
    ax = axis(fig,(.105,.17,.83,.54))
    ax.scatter(col(au,"coverage",100),col(au,"auto_precision",100),s=110,color=blue)
    for idx,offset in [(0,(-14,12)),(1,(-64,14)),(5,(-105,22)),(8,(12,-3)),(10,(10,12))]:
        r = au[idx]
        pt = float(r["coverage"])*100,float(r["auto_precision"])*100
        if idx==5:
            ax.scatter(*pt,s=220,color=amber,marker="*",zorder=4)
        ax.annotate({1:"0.55–0.70",5:"Production 0.75"}.get(idx,r["threshold"]),pt,
                    xytext=offset,textcoords="offset points",weight="bold")
    ax.margins(.12,.22)
    ax.set(xlabel="Automatic coverage (%)",ylabel="Automatic precision (%)")
    export(fig,"07_precision_coverage",f"Production precision {pct(a,'auto_precision')} at {pct(a,'coverage')} coverage. At 0.90 precision is {pct(au[8],'auto_precision')} with {pct(au[8],'coverage')} coverage.")

    scale = load("scalability_summary")
    stats = load("runtime_summary")
    complete = [r for r in scale if r["status"]=="complete"]
    sizes = col(complete,"interfaces")
    missing = [r["interfaces"] for r in scale if r["status"]!="complete"]
    fig = page("Measured runtime by workload","Median and interquartile range   /   Separate synthetic workloads   /   "+
               ("Timeout at "+", ".join(missing) if missing else "All sizes completed"),"08")
    ax = axis(fig,(.105,.23,.84,.49))
    keys = ["greedy","hungarian","pipeline"]
    lines(ax,sizes,[(label,col(complete,k)) for k,label in zip(keys,["Weighted greedy","Weighted Hungarian","Full analysis"])])
    for k,color in zip(keys,[blue,amber,teal]):
        rows = [r for r in stats if r["stage"]==k and r["status"]=="complete"]
        ax.fill_between(sizes,col(rows,"q1"),col(rows,"q3"),alpha=.19,color=color)
    ax.set(yscale="log",xticks=col(scale,"interfaces"),xlabel="Interfaces",ylabel="Median time (ms, log scale)")
    export(fig,"08_computational_scalability","Assignments use a precomputed similarity matrix. Full analysis includes parsing and validation.")
    fig = page("Isolated stage timings","Separate measurements overlap. Assignment includes cost conversion. Full analysis is timed independently.","09")
    ax = axis(fig,(.11,.16,.84,.52))
    keys = ["parse","matrix","cost","greedy","hungarian","policy","validation","pipeline"]
    for j,r in enumerate(complete[::2]):
        ax.scatter([i+(j-1)*.18 for i in range(8)],[float(r[k]) for k in keys],s=110,
               label=r["interfaces"]+" interfaces",color=[grey,blue,teal][j],marker=["o","s","^"][j])
    ax.set_xticks(range(8),["Parse","Matrix","Cost","Greedy","Hungarian","Policy","Validate","Full run"])
    ax.set(yscale="log",ylabel="Median time (ms, log scale)")
    ax.legend(loc="lower left",bbox_to_anchor=(0,1),ncol=3)
    export(fig,"09_runtime_breakdown","Log scale compares isolated timings. Do not add medians to estimate latency.")
    errors = load("error_breakdown")
    fig = page("Where weighted Hungarian made errors",
               f"{a['errors']} incorrect interface decisions   /   Each error appears exactly once","10")
    ax = axis(fig,(.335,.17,.59,.54))
    desc = {"missed":"Missed link • unmatched","wrong_pair":"Wrong target • automatic","false_link":"False link • provisional"}
    bars = ax.barh(range(len(errors)),col(errors,"count"),color=[amber,grey,blue],height=.48)
    ax.set_yticks(range(len(errors)),[desc[r["category"]] for r in errors])
    ax.bar_label(bars,padding=6,weight="bold")
    ax.set(xlabel="Interfaces",xlim=(0,max(col(errors,"count"))*1.15))
    export(fig,"10_error_distribution","Wrong targets contribute to both pair FP and FN, but count once here.")
    finish(root,summary,overall,sc,md,pdf,book)


def finish(root,s,overall,sc,md,pdf,book):
    reports = root/"reports"
    a = overall[-1]
    title = "ThreatForge Experimental Evaluation of Interface-to-Function Mapping"
    fig = plt.figure(figsize=(16,9))
    fig.text(.04,.92,title,weight="bold",size=23)
    fig.text(.04,.86,"Controlled synthetic benchmark | PID 07300",color=teal,size=16)
    values = [a["N"],len(overall)]+[f"{float(a[k]):.2%}" for k in ("accuracy","f1","auto_precision","coverage")]
    for j,(label,value) in enumerate(zip(["Interfaces","Algorithms","Accuracy","Pair F1","Auto precision","Auto coverage"],values)):
        x = .045+.159*j
        fig.text(x,.755,str(value),weight="bold",color=blue if j>1 else navy,size=23)
        fig.text(x,.715,label,size=13,color=grey)
    comparison(axis(fig,(.075,.25,.425,.34)),overall,True)
    heat(axis(fig,(.635,.25,.33,.34)),sc,True)
    fig.text(.64,.635,"Decision accuracy by scenario",weight="bold")
    gains = [r["scenario"] for r in read(root,"scenario_stability") if int(r["gain"])>0]
    takeaway = f"Hungarian recovered {int(a['correct'])-int(overall[2]['correct'])} more decisions than weighted greedy. All gains came from " + " and ".join(gains) + "."
    fig.text(.04,.125,takeaway,weight="bold",size=16)
    fig.text(.04,.067,"Codex-authored examples share templates. Results include provisional suggestions and cannot establish real-world accuracy.",color=grey)
    for ext in ("pdf","png"):
        fig.savefig(reports/("ThreatForge_Research_Overview."+ext),dpi=300)
    plt.close(fig)
    m = s["missing_metadata_results"]
    gap = s["architecture_stability"]
    scen = s["scenario_stability"]
    last = s["scalability_summary"][-1]
    runtime = (f"At {last['interfaces']} interfaces and {last['candidates']} candidates, the matrix took "
               f"{last['matrix']:.2f} ms and the complete pipeline took {last['pipeline']:.2f} ms (medians)."
               if last["status"]=="complete" else "Largest workload exceeded its budget.")
    sections = [
        ("Study design and method",[
            ("Objective", "Measure matching quality, reliance on metadata, threshold trade-offs and computational cost using the frozen M4B examples."),
            ("Benchmark",f"{a['N']} interfaces, {a['linked']} reference links, {a['nulls']} nulls and {sum(x['candidates'] for x in s['dataset'])} functions. Codex authored both inputs and labels. No independent human review."),
            ("Method","Raw exact and normalized fuzzy baselines use names. Weighted methods share 40/30/20/10 percent name, protocol, type and field weights. Hungarian maximizes eligible similarity. Eligibility 0.50 and automatic acceptance 0.75 are production settings."),
            ("Counting","Provisional links count as suggestions. Accuracy includes correct nulls. Wrong targets count once in accuracy but contribute both false positive and false negative pairs. Automatic precision excludes provisional links.")]),
        ("Interpretation and stability",[
            ("Paired outcomes",takeaway+f" Leaving out one architecture gives {gap['minimum']:.2f} to {gap['maximum']:.2f} points. Omitting a scenario gives {scen['minimum']:.2f} to {scen['maximum']:.2f} points."),
            ("Exploratory alternatives",f"On D4, fixed accuracy was {m[3]['accuracy']:.1%} and available-weight accuracy was {m[4]['accuracy']:.1%}. Requiring two available features reduced automatic coverage to {m[5]['coverage']:.1%}. Known disagreements remain in the denominator."),
            ("Runtime",runtime+" Two warmups include the pilot. Full runs use ten repeats through 50 interfaces and five above. A separate process has 240 seconds per size."),
            ("Limits","Repeated templates, only ten nulls and synthetic labels restrict inference. Score optimality cannot resolve absent intent. No statistical significance, real-world security assurance or publication readiness is claimed.")]),
        ("Reproduction and next questions",[
            ("Project environment","From ThreatForge, use the project Python 3.12 environment. Run python -m t3.research.experiments.run --full. The default experiment seed is 7300. Check the printed run directory and manifests."),
            ("Figures","Using the isolated plotting Python, run python t3/research/experiments/charts.py RUN_DIRECTORY. The CSVs retain full precision. See the package README for PowerShell commands."),
            ("Reliability","Check the frozen hashes and compare numerical CSVs across repeats. Timing samples are machine dependent. No thresholds or weights have been promoted to production."),
            ("Further evaluation","Predeclare any candidate changes and test on independent, human-reviewed, held-out architectures, richer ambiguous labels and more unmatched examples. Treat reused M4B results as exploratory.")])]
    ab = s["ablation_results"]
    w = s["weight_sensitivity"]
    au = s["automatic_threshold_results"]
    errors = ", ".join(f"{r['count']} {r['category'].replace('_',' ')}" for r in s["error_breakdown"])
    sections.insert(1,("What changed the decisions?",[
        ("Feature removal",f"Removing protocol raised accuracy to {ab[2]['accuracy']:.2%} but sent {ab[2]['reviews']} suggestions to review. Removing fields lowered accuracy to {ab[4]['accuracy']:.2%}. Weights were renormalized after removal."),
        ("Sensitivity",f"Accuracy ranged from {min(r['accuracy'] for r in w):.2%} to {max(r['accuracy'] for r in w):.2%} across eight weight settings. Lowering eligibility to 0.30 admitted more pairs and increased the review queue."),
        ("Acceptance",f"At 0.90 automatic precision was {au[8]['auto_precision']:.2%} with coverage {au[8]['coverage']:.2%}. Even at 1.00, {au[-1]['wrong_auto']} incorrect automatic links remained."),
        ("Error audit",errors+". These are mutually exclusive decisions. Repeated zone labels can hide intended distinctions. Review suggestions require human confirmation.")]))
    for j,(heading,items) in enumerate(sections,11):
        pagefig = page(heading,"Engineering review   /   M4C",str(j))
        md.append("## "+heading)
        for k,(label,body) in enumerate(items):
            y = .70-.165*k
            pagefig.text(.055,y,label,weight="bold",color=teal,size=15)
            pagefig.text(.055,y-.018,textwrap.fill(body,121),va="top",size=13,linespacing=1.32)
            md.append(f"**{label}**  {body}")
        pdf.savefig(pagefig)
        plt.close(pagefig)
    pdf.close()
    (reports/(book+".md")).write_text("\n\n".join(md),encoding="utf8")
    path = root/"manifests/experiment_manifest.json"
    meta = json.loads(path.read_text())
    meta["plotting"] = {p:version(p) for p in ("matplotlib","numpy","pillow")}
    meta["plot_command"] = "python t3/research/experiments/charts.py RUN_DIRECTORY"
    meta["files"] = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
    path.write_text(json.dumps(meta,indent=2),encoding="utf8")


if __name__=="__main__":
    make(Path(sys.argv[1]))
