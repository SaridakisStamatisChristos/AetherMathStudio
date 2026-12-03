import numpy as np
from matplotlib.patches import Circle
from .render import COLORS
from .science_render import topology
def construction(fig,ax,r,fg):
    a=r.arrays;p=a["vertices"];p=np.vstack([p,p[0]])
    ax.plot(*p.T,"o-",color=COLORS[0],label="Triangle")
    for key,rad,c in [("circumcenter","circumradius",COLORS[1]),("incenter","inradius",COLORS[2])]:
        v=a[key];ax.add_patch(Circle(v,r.metrics[rad],fill=False,color=c,lw=1.5));ax.scatter(*v,color=c,label=key)
    for i,mid in enumerate(a["midpoints"]):
        ax.plot(*np.column_stack([mid,a["circumcenter"]]),ls=":",color=COLORS[1])
    ax.autoscale_view();ax.set_aspect("equal")
def curvature(fig,ax,r,fg):
    a=r.arrays;im=ax.scatter(a["x"],a["y"],c=a["curvature"],s=5,cmap="coolwarm");fig.colorbar(im,ax=ax,label="Signed curvature");ax.set_aspect("equal")
def homology(fig,ax,r,fg):
    topology(fig,ax,r,fg);ax.set_xlabel("F2 Betti numbers: "+str(r.metrics["betti"]))
def persistence(fig,ax,r,fg):
    a=r.arrays;finite=np.concatenate([a[k][np.isfinite(a[k])] for k in ("H0","H1")]);cap=max(1,float(finite.max()) if finite.size else 1)*1.15
    j=0
    for i,k in enumerate(("H0","H1")):
        for (birth,death),essential in zip(a[k],a[k+"_essential"]):
            ax.hlines(j,birth,cap if essential else death,color=COLORS[i],lw=3)
            if essential:ax.scatter(cap,j,marker=">",color=COLORS[i])
            j+=1
    ax.set_xlabel("Filtration distance");ax.set_ylabel("H0 then H1 bars; arrow = surviving")
RENDERERS={"construction":construction,"curvature":curvature,"homology":homology,"persistence":persistence}
