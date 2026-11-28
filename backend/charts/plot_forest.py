"""Forest plot with complete confidence intervals and adaptive export."""
import numpy as np
import matplotlib.pyplot as plt
from charts.style import GMS_GRAY, LINE_WEIGHT
from charts.palettes import get_color


def plot_forest(labels,effects,ci_low,ci_high,null_value=1.0,
                log_scale=True,xlabel="Effect size",title="",
                save_path="forest.png",palette="gms",dpi=300,fmt="png"):
    arrays=[np.asarray(v,dtype=float) for v in (effects,ci_low,ci_high)]
    if not labels or any(len(a)!=len(labels) for a in arrays):
        raise ValueError("Forest plot labels and estimate/CI arrays must have equal non-zero lengths.")
    effects,ci_low,ci_high=arrays
    if not np.isfinite(np.column_stack(arrays)).all():
        raise ValueError("Forest plot estimates and confidence intervals must be finite.")
    if np.any(ci_low>ci_high):
        raise ValueError("Every lower confidence limit must be <= its upper limit.")
    if log_scale and (np.any(ci_low<=0) or np.any(effects<=0)):
        raise ValueError("Log-scale forest plots require positive estimates and confidence limits.")
    n=len(labels); y=np.arange(n)[::-1]
    fig,ax=plt.subplots(figsize=(8,max(3,.42*n+1.5)))
    for i,(effect,lo,hi) in enumerate(zip(effects,ci_low,ci_high)):
        yy=y[i]
        ax.plot([lo,hi],[yy,yy],color="black",linewidth=LINE_WEIGHT,zorder=2)
        ax.plot([lo,lo],[yy-.11,yy+.11],color="black",linewidth=LINE_WEIGHT)
        ax.plot([hi,hi],[yy-.11,yy+.11],color="black",linewidth=LINE_WEIGHT)
        ax.scatter([effect],[yy],s=55,color=get_color(palette,i),
                   edgecolor="black",linewidth=.7,zorder=3)
    ax.axvline(null_value,color=GMS_GRAY,linestyle="--",linewidth=1)
    ax.set_yticks(y); ax.set_yticklabels([str(v) for v in labels],fontsize=8)
    ax.set_xlabel(xlabel or "Effect size")
    if title: ax.set_title(title,fontsize=11,pad=12)
    if log_scale: ax.set_xscale("log")
    ax.set_ylim(-.6,n-.4)
    ax.grid(axis="x",linestyle=":",color="#e2e8f0",linewidth=.6)
    fig.tight_layout()
    fig.savefig(save_path,dpi=dpi,format=fmt,bbox_inches="tight",pad_inches=.2)
    plt.close(fig)
    return save_path
