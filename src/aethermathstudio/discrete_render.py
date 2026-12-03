import numpy as np
from .render import COLORS
def graph(fig,ax,r,fg):
    a=r.arrays;p=a["positions"];forest={tuple(sorted(map(int,e[:2]))) for e in a["forest"]}
    for u,v,w in a["edges"]:
        u,v=int(u),int(v);c=COLORS[2] if tuple(sorted((u,v))) in forest else COLORS[0]
        if r.metrics["directed"]:ax.annotate("",xy=p[v],xytext=p[u],arrowprops={"arrowstyle":"->","color":c,"shrinkA":10,"shrinkB":10})
        else:ax.plot(*np.column_stack([p[u],p[v]]),color=c,alpha=.7)
        if len(a["edges"])<=40:ax.text(*((p[u]+p[v])/2),f"{w:g}",color=fg,fontsize=8)
    ax.scatter(*p.T,c=[COLORS[2] if i==r.metrics["source"] else COLORS[1] for i in range(len(p))],s=55,zorder=3)
    if len(p)<=60:
        for i,(x,y) in enumerate(p):ax.text(x*1.12,y*1.12,str(i),color=fg,ha="center",va="center")
    ax.set_aspect("equal");ax.set_axis_off()
def combinatorics(fig,ax,r,fg):
    a=r.arrays
    if "log10_coefficients" in a:
        im=ax.imshow(np.ma.masked_invalid(a["log10_coefficients"]),origin="upper",cmap="viridis");fig.colorbar(im,ax=ax,label="log10 exact binomial coefficient")
    else:ax.plot(a["index"],a["signed_log10"],"o-",color=COLORS[0]);ax.set_ylabel("signed log10(1+|value|)")
def modular(fig,ax,r,fg):
    a=r.arrays;ax.stem(a["exponent"],a["normalized_residue"],linefmt=COLORS[0],markerfmt="o",basefmt=" ");ax.set_xlabel("Exponent");ax.set_ylabel("Residue / (modulus−1)")
def cellular(fig,ax,r,fg):
    a=r.arrays;ax.imshow(a["field"],origin="upper",cmap="gray",vmin=0,vmax=1,interpolation="nearest");ax.set_title(r.title+" | tick "+str(r.metrics["tick"]),color=fg,parse_math=False)
    inset=ax.inset_axes([.56,.04,.4,.24]);inset.set_facecolor(ax.get_facecolor());inset.plot(a["population"],color=COLORS[0]);inset.axvline(r.metrics["tick"],color=COLORS[2]);inset.tick_params(colors=fg,labelsize=7)
RENDERERS={"graph":graph,"combinatorics":combinatorics,"modular":modular,"cellular":cellular}
