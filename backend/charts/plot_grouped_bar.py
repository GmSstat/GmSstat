"""Adaptive grouped count bar chart; preserves supplied category order."""
import numpy as np
import matplotlib.pyplot as plt
from charts.style import GMS_GRAY, LINE_WEIGHT
from charts.palettes import get_color


def plot_grouped_bar(table,row_labels,col_labels,ylabel="Count",title="",
                    p_value=None,save_path="grouped_bar.png",dpi=300,
                    fmt="png",p_display="both",palette="gms",xlabel=""):
    table=np.asarray(table,dtype=float)
    if table.ndim!=2 or not table.size:
        raise ValueError("Grouped bar plot requires a non-empty table.")
    n_rows,n_cols=table.shape
    if n_rows!=len(row_labels) or n_cols!=len(col_labels):
        raise ValueError("Grouped bar labels do not match the table dimensions.")
    width=min(22,max(6,.65*n_rows+2.8))
    fig,ax=plt.subplots(figsize=(width,5))
    x=np.arange(n_rows); bar_width=.82/max(n_cols,1)
    max_bar=float(np.nanmax(table)) if np.isfinite(table).any() else 0
    for j,label in enumerate(col_labels):
        counts=table[:,j]
        offset=(j-(n_cols-1)/2)*bar_width
        bars=ax.bar(x+offset,counts,width=bar_width*.94,
                    color=get_color(palette,j),edgecolor="black",
                    linewidth=.45,label=str(label))
        if n_rows*n_cols<=100:
            for bar,val in zip(bars,counts):
                if np.isfinite(val):
                    ax.annotate(f"{val:g}",(bar.get_x()+bar.get_width()/2,bar.get_height()),
                                xytext=(0,3),textcoords="offset points",
                                ha="center",va="bottom",fontsize=7)
    ax.set_xticks(x)
    ax.set_xticklabels([str(v) for v in row_labels],
                       rotation=40 if n_rows>6 else 0,
                       ha="right" if n_rows>6 else "center")
    ax.set_ylabel(ylabel)
    if xlabel: ax.set_xlabel(xlabel)
    if title: ax.set_title(title,fontsize=11,pad=12)
    legend_cols=min(4,max(1,n_cols))
    ax.legend(frameon=False,loc="upper center",bbox_to_anchor=(.5,-.22),
              ncol=legend_cols,fontsize=8)
    span=max(max_bar,1.0)
    upper=max_bar+span*.15
    if p_value is not None and n_rows>=2 and p_display!="none":
        y=max_bar+span*.08; tick=span*.025
        ax.plot([0,0,n_rows-1,n_rows-1],[y,y+tick,y+tick,y],
                color="black",linewidth=LINE_WEIGHT)
        label="p < 0.001" if p_value<.001 else f"p = {p_value:.3f}"
        if p_display=="stars":
            label=_stars(p_value)
        elif p_display=="both":
            label += "  "+_stars(p_value)
        ax.text((n_rows-1)/2,y+tick*1.2,label,ha="center",va="bottom",fontsize=9)
        upper=y+tick*3
    ax.set_ylim(0,upper if upper>0 else 1)
    fig.tight_layout()
    fig.savefig(save_path,dpi=dpi,format=fmt,bbox_inches="tight",pad_inches=.22)
    plt.close(fig)
    return save_path


def _stars(p):
    if p<.001:return "***"
    if p<.01:return "**"
    if p<.05:return "*"
    return "ns"
