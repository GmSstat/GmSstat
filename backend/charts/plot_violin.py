"""Violin plot with individual observations and adaptive layout."""
import numpy as np
import matplotlib.pyplot as plt
from charts.style import LINE_WEIGHT
from charts.palettes import get_color


def plot_violin(groups, ylabel="", p_value=None, save_path="violin.png",
                dpi=300, fmt="png", p_display="both", palette="gms",
                title="", xlabel=""):
    names = list(groups.keys())
    data = [np.asarray(groups[n], dtype=float) for n in names]
    data = [v[np.isfinite(v)] for v in data]
    if not names or any(len(v)==0 for v in data):
        raise ValueError("Each violin group must contain at least one numeric value.")
    fig, ax = plt.subplots(figsize=(min(20,max(5,.65*len(names)+2)),4.8))
    parts = ax.violinplot(data,positions=range(len(names)),widths=.7,
                          showmeans=False,showmedians=True,showextrema=False)
    for i, body in enumerate(parts["bodies"]):
        body.set_facecolor(get_color(palette,i)); body.set_alpha(.5)
        body.set_edgecolor("black"); body.set_linewidth(.8)
    parts["cmedians"].set_color("black"); parts["cmedians"].set_linewidth(LINE_WEIGHT)
    rng=np.random.default_rng(42)
    for i,vals in enumerate(data):
        jitter=rng.uniform(-.08,.08,size=len(vals))
        ax.scatter(np.full(len(vals),i)+jitter,vals,color=get_color(palette,i),
                   s=8,alpha=.55,zorder=3)
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(names,rotation=35 if len(names)>6 else 0,
                       ha="right" if len(names)>6 else "center")
    ax.set_ylabel(ylabel or "")
    if xlabel: ax.set_xlabel(xlabel)
    ax.set_title(title or "Violin plot",fontsize=11,pad=12)
    low=min(float(v.min()) for v in data); high=max(float(v.max()) for v in data)
    span=max(high-low,abs(high)*.1,1.0); upper=high+span*.1
    if p_value is not None and len(names)==2 and p_display!="none":
        y=high+span*.08; tick=span*.025
        ax.plot([0,0,1,1],[y,y+tick,y+tick,y],color="black",linewidth=LINE_WEIGHT)
        label="p < 0.001" if p_value<.001 else f"p = {p_value:.3f}"
        if p_display=="stars": label=_stars(p_value)
        elif p_display=="both": label += "  "+_stars(p_value)
        ax.text(.5,y+tick*1.2,label,ha="center",va="bottom",fontsize=10)
        upper=y+tick*3
    ax.set_ylim(low-span*.08,upper)
    fig.tight_layout()
    fig.savefig(save_path,dpi=dpi,format=fmt,bbox_inches="tight",pad_inches=.18)
    plt.close(fig)
    return save_path


def _stars(p):
    if p is None:return ""
    if p<.001:return "***"
    if p<.01:return "**"
    if p<.05:return "*"
    return "ns"
