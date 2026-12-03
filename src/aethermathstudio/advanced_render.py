"""Advanced numerical scene renderers."""
from .render import COLORS
def numerical(fig,ax,r,fg):
    a=r.arrays;k=r.kind
    if k=="fourier":
        ax.plot(a["x"],a["y"],color=COLORS[0],label="Samples")
        ax.plot(a["x"],a["reconstruction"],color=COLORS[2],ls="--",label="Truncated inverse FFT")
        inset=ax.inset_axes([.57,.57,.4,.35]);inset.set_facecolor(ax.get_facecolor());inset.bar(a["frequency"],a["amplitude"],width=max(a["frequency"][1]*.75,1e-15),color=COLORS[1]);inset.tick_params(colors=fg,labelsize=7);inset.set_title("One-sided amplitude",color=fg,fontsize=9)
    elif k=="quadrature":
        ax.plot(a["x"],a["y"],color=COLORS[0],label="Integrand")
        inset=ax.inset_axes([.57,.57,.4,.35]);inset.set_facecolor(ax.get_facecolor())
        for name,c in [("trapezoid",COLORS[0]),("simpson",COLORS[2])]:
            key=name+"_error";inset.plot(a["intervals"],a.get(key,a[name]),"o-",color=c,label=name)
        inset.set_xscale("log");inset.tick_params(colors=fg,labelsize=7);inset.set_title("Error vs intervals" if "simpson_error" in a else "Refinement",color=fg,fontsize=9)
    else:
        ax.plot(a["x"],a["y"],color=COLORS[0],label="Function")
        if k=="interpolation":ax.scatter(*a["knots"].T,color=COLORS[2],label="Knots",zorder=3)
        elif k=="root":
            ax.axhline(0,color=fg,alpha=.4)
            if r.metrics["root"] is not None:ax.scatter(r.metrics["root"],0,color=COLORS[2],label="Accepted root",zorder=3)
        elif k=="optimization":ax.scatter(r.metrics["candidate"],r.metrics["value"],color=COLORS[2],label="Candidate",zorder=3)
RENDERERS={k:numerical for k in ("root","optimization","interpolation","fourier","quadrature")}
