"""Run with the optional plotting environment and an existing M4D output directory."""
import csv
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def draw(root):
    with (root/"heldout_comparison.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    old,new = rows[::2],rows[1::2]
    navy,blue,teal = "#102A43","#3967bf","#087569"
    fig = plt.figure(figsize=(14,8),facecolor="#f6f9fc")
    def label(x,y,s,size=14,color=navy,bold=False):
        fig.text(x,y,s,fontsize=size,color=color,weight="bold" if bold else "normal")
    label(.055,.92,"THREATFORGE    /    PID 07300    /    M4D                                        SYNTHETIC EVALUATION",13,teal,True)
    label(.055,.83,"How well did the matching methods transfer?",27,navy,True)
    label(.055,.77,"Decision accuracy includes correct abstentions. Provisional suggestions count as links.")
    ax = fig.add_axes([.19,.19,.49,.46])
    for group,offset,color,name in [(old,-.18,blue,"Original · 120"),(new,.18,teal,"Held-out · 60")]:
        bars = ax.barh([j+offset for j in range(7)],[100*float(r["accuracy"]) for r in group],
                       height=.33,color=color,label=name)
        ax.bar_label(bars,fmt="%.1f%%",padding=3)
    ax.set_yticks(range(7),["Raw exact","Fuzzy","Weighted greedy","Production","Available","Evidence-aware","Equal weights"],size=12)
    ax.set_xlim(0,108)
    ax.invert_yaxis()
    ax.legend(loc="lower left",bbox_to_anchor=(0,1),ncol=2,frameon=False)
    ax.spines[:].set_visible(False)
    ax.set_xlabel("Correct decisions (%)")
    h,m = new[3:5]
    label(.71,.66,"Primary comparison",16,teal,True)
    label(.71,.57,f"{(float(m['accuracy'])-float(h['accuracy']))*100:+.2f} pp",26,navy,True)
    label(.71,.51,"Available minus production",13)
    label(.71,.41,f"{h['correct']} → {m['correct']} correct / 60",16,navy,True)
    label(.71,.34,f"{h['wrong_auto']} → {m['wrong_auto']} wrong automatic links",13)
    label(.71,.24,"12 designs · 48 links · 12 nulls",13)
    label(.055,.055,"Codex-authored inputs and labels. Different populations. No independent validation or production changes.",12)
    for ext in ("png","svg","pdf"):
        name = "ThreatForge_M4D_Research_Summary" if ext=="pdf" else "ThreatForge_Heldout_Comparison"
        fig.savefig(root/(name+"."+ext),dpi=300)
    plt.close(fig)


if __name__=="__main__":
    draw(Path(sys.argv[1]))
