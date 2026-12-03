from .render import COLORS
def evolution(fig,ax,r,fg):
    a=r.arrays;im=ax.imshow(a["u"],origin="lower",aspect="auto",extent=[a["x"][0],a["x"][-1],a["t"][0],a["t"][-1]],cmap="coolwarm")
    fig.colorbar(im,ax=ax,label="u(x,t)");ax.axhline(r.metrics["slice_time"],color=COLORS[2],ls="--");ax.set_ylabel("t")
    inset=ax.inset_axes([.56,.60,.40,.34]);inset.set_facecolor(ax.get_facecolor());inset.plot(a["x"],a["slice"],color=COLORS[0]);inset.tick_params(colors=fg,labelsize=7);inset.set_title("Selected time slice",color=fg,fontsize=9)
def poisson(fig,ax,r,fg):
    a=r.arrays;im=ax.contourf(a["x"],a["y"],a["z"],levels=24,cmap="viridis");fig.colorbar(im,ax=ax,label="u(x,y)")
def refinement(fig,ax,r,fg):
    h=r.arrays["h"];error=r.arrays["error"];ax.loglog(h,error,"o-",color=COLORS[0],label="Measured infinity error")
    if error[0]>0:ax.loglog(h,error[0]*(h/h[0])**2,"--",color=COLORS[2],label="Second-order reference")
    ax.set_xlabel("Grid spacing h");ax.set_ylabel("Maximum absolute error");ax.invert_xaxis()
RENDERERS={"pde_convergence":refinement,"heat":evolution,"wave":evolution,"poisson":poisson}
