"""Paired before/after plot preserving the supplied pair order."""
import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
from charts.style import LINE_WEIGHT, ERROR_CAP_SIZE
from charts.palettes import get_color


def plot_paired_line(pairs,labels,ylabel="",p_value=None,save_path="paired_line.png",
                     dpi=300,fmt="png",p_display="both",palette="gms",
                     title="",xlabel=""):
    pairs=np.asarray(pairs,dtype=float)
    if pairs.ndim!=2 or pairs.shape[1]!=2 or len(pairs)==0:
        raise ValueError("Paired plot requires at least one (before, after) pair.")
    if not np.isfinite(pairs).all():
        raise ValueError("Paired plot requires complete numeric pairs.")
    fig,ax=plt.subplots(figsize=(6,4.8))
    for before,after in pairs:
        ax.plot([0,1],[before,after],color="#b8c2cf",linewidth=.8,alpha=.7,zorder=1)
    for col in range(2):
        ax.scatter(np.full(len(pairs),col),pairs[:,col],color=get_color(palette,col),
                   s=25,alpha=.8,edgecolor="black",linewidth=.3,zorder=3)
    means=pairs.mean(axis=0)
    cis=[]
    for col in pairs.T:
        n=len(col)
        cis.append(float(stats.sem(col)*stats.t.ppf(.975,n-1)) if n>1 else 0.0)
    ax.errorbar([0,1],means,yerr=cis,fmt="none",ecolor="black",
                capsize=ERROR_CAP_SIZE,linewidth=LINE_WEIGHT,zorder=4)
    ax.set_xticks([0,1]); ax.set_xticklabels(labels)
    ax.set_ylabel(ylabel or "")
    if xlabel: ax.set_xlabel(xlabel)
    if title: ax.set_title(title,fontsize=11,pad=12)
    ax.set_xlim(-.4,1.4)
    low=float(np.min(pairs)); high=float(np.max(pairs))
    span=max(high-low,abs(high)*.1,1.0)
    upper=high+span*.12
    if p_value is not None and p_display!="none":
        y=high+span*.08; tick=span*.025
        ax.plot([0,0,1,1],[y,y+tick,y+tick,y],color="black",linewidth=LINE_WEIGHT)
        label="p < 0.001" if p_value<.001 else f"p = {p_value:.3f}"
        if p_display=="stars":
            label=_stars(p_value)
        elif p_display=="both":
            label += "  "+_stars(p_value)
        ax.text(.5,y+tick*1.2,label,ha="center",va="bottom",fontsize=10)
        upper=y+tick*3
    ax.set_ylim(low-span*.08,upper)
    fig.tight_layout()
    fig.savefig(save_path,dpi=dpi,format=fmt,bbox_inches="tight",pad_inches=.18)
    plt.close(fig)
    return save_path


def _stars(p):
    if p<.001:return "***"
    if p<.01:return "**"
    if p<.05:return "*"
    return "ns"
