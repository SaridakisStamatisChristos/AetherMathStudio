"""Domain-specific visual layers for the shared renderer."""
import numpy as np
from matplotlib.colors import hsv_to_rgb
from .render import COLORS

def calculus(fig,ax,r,fg):
    a=r.arrays;ax.plot(a["plot_x"],a["plot_y"],color=COLORS[0],label="Difference / function")
    ax.fill_between(a["plot_x"],0,a["plot_y"],alpha=.14,color=COLORS[0])
    ax.bar(a["rect_x"],a["rect_y"],width=r.metrics["rectangle_width"],alpha=.22,color=COLORS[2],label="Midpoint rectangles")
    if "tangent" in a:ax.plot(a["x"],a["tangent"],color=COLORS[1],ls="--",label="Tangent")
def matrix(fig,ax,r,fg):
    a=r.arrays;A=a["matrix"];v=a["vector"];n=len(v)
    def line(p,q,**kw):ax.plot(*np.column_stack([p,q]),**kw)
    origin=np.zeros(n)
    for j in range(n):
        base=np.eye(n)[:,j]
        line(origin,base,ls="--",color=COLORS[j],alpha=.5)
        line(origin,A[:,j],color=COLORS[j],lw=3)
    line(origin,v,color=fg,ls="--",label="v")
    line(origin,a["transformed"],color=COLORS[3],label="Av",lw=2)
    from itertools import product
    for bits in product([0,1],repeat=n):
        p=np.array(bits)
        for j in range(n):
            if bits[j]==0:
                q=p+np.eye(n)[j];line(p,q,color=fg,alpha=.25,ls="--")
                line(A@p,A@q,color=COLORS[0],alpha=.7)
    for j,eig in enumerate(a["eigenvalues"]):
        vec=a["eigenvectors"][:,j]
        if abs(eig.imag)<1e-10 and np.max(np.abs(vec.imag))<1e-10:line(-vec.real,vec.real,color=COLORS[2],ls=":",lw=1)
    if n==2:ax.set_aspect("equal")
    else:ax.set_box_aspect((1,1,1))
def field(fig,ax,r,fg):
    a=r.arrays;p=a["p"].copy();q=a["q"].copy();mag=a["magnitude"]
    if r.metrics["normalize"]:
        p=np.divide(p,mag,out=np.zeros_like(p),where=mag>0);q=np.divide(q,mag,out=np.zeros_like(q),where=mag>0)
        p[~np.isfinite(mag)]=np.nan;q[~np.isfinite(mag)]=np.nan
    mesh=ax.quiver(a["x"],a["y"],p,q,mag,cmap="viridis")
    cb=fig.colorbar(mesh,ax=ax,label="Original magnitude");cb.ax.tick_params(colors=fg);cb.ax.yaxis.label.set_color(fg)
    for path in a["streamlines"]:ax.plot(path[:,0],path[:,1],color=COLORS[0],lw=.7,alpha=.8)
    ax.set_aspect("equal")
def ode(fig,ax,r,fg):
    a=r.arrays
    for j,p in enumerate(a["paths"]):
        if r.metrics["view_mode"]=="time" or p.shape[1]==1:
            ax.set_xlabel("t")
            for k in range(p.shape[1]):ax.plot(a["t"],p[:,k],color=COLORS[(j+k)%len(COLORS)],label=f"state {j+1}:{k+1}")
        else:ax.plot(*(p[:,k] for k in range(p.shape[1])),color=COLORS[j%len(COLORS)],lw=1,label=f"trajectory {j+1}")
def fractal(fig,ax,r,fg):
    a=r.arrays;data=np.ma.masked_where(~a["escaped"],a["counts"])
    import matplotlib
    from matplotlib.colors import PowerNorm,ListedColormap
    cmap=ListedColormap(matplotlib.colormaps["magma"](np.linspace(.17,.98,256))).with_extremes(bad="#070b15")
    im=ax.imshow(data,origin="lower",extent=r.metrics["extent"],cmap=cmap,norm=PowerNorm(.35,vmin=1,vmax=max(2,int(a["counts"].max()))),interpolation="nearest")
    cb=fig.colorbar(im,ax=ax,label="Escape update (power scale)");cb.ax.tick_params(colors=fg);cb.ax.yaxis.label.set_color(fg)
def complex_field(fig,ax,r,fg):
    a=r.arrays;phase=a["phase"];mag=a["magnitude"];valid=np.isfinite(mag)
    hue=np.where(valid,(phase/(2*np.pi))%1,0)
    with np.errstate(invalid="ignore",divide="ignore"):
        brightness=np.where(valid,1-np.exp(-np.log1p(mag)),1)
    rgb=hsv_to_rgb(np.stack([hue,np.where(valid,1.,0.),brightness],axis=-1))
    ax.imshow(rgb,origin="lower",extent=r.metrics["extent"],interpolation="nearest")
    ax.set_xlabel("Re(z) | red: 0, cyan: ±π");ax.set_ylabel("Im(z)")
def geometry(fig,ax,r,fg):
    p=r.arrays["vertices"];kind=r.metrics["primitive"]
    if kind=="polygon":p=np.vstack([p,p[0]])
    ax.plot(p[:,0],p[:,1],"-" if kind=="circle" else "o-",color=COLORS[0]);ax.set_aspect("equal")
def topology(fig,ax,r,fg):
    a=r.arrays;v=a["vertices"];angles=np.arange(len(v))*2*np.pi/len(v)
    coords=dict(zip(v,np.column_stack([np.cos(angles),np.sin(angles)])))
    for face in a["faces"]:
        p=np.array([coords[x] for x in face]);ax.fill(p[:,0],p[:,1],alpha=.1,color=COLORS[1])
    for edge in a["edges"]:
        p=np.array([coords[x] for x in edge]);ax.plot(p[:,0],p[:,1],color=COLORS[0],alpha=.65)
    ax.scatter(np.cos(angles),np.sin(angles),color=COLORS[2],s=15);ax.set_aspect("equal")
    ax.set_xlabel("Abstract incidence | χ = "+str(r.metrics["chi"]))
def probability(fig,ax,r,fg):
    a=r.arrays
    if "points" in a:
        p=a["points"];mask=a["inside"]
        for yes in (True,False):ax.scatter(*p[mask==yes].T,s=3,color=COLORS[0 if yes else 2],alpha=.7)
        t=np.linspace(0,np.pi/2,200);ax.plot(np.cos(t),np.sin(t),color=fg);ax.set_aspect("equal")
    else:
        if r.metrics["discrete"]:
            ax.stem(a["x"],a["density"],linefmt=COLORS[0],markerfmt="o",basefmt=" ",label="PMF")
        else:
            ax.plot(a["x"],a["density"],color=COLORS[0],label="PDF")
        if r.metrics["histogram_mode"]=="density":
            ax.stairs(a["histogram"],a["bin_edges"],fill=True,alpha=.25,color=COLORS[1],label="Sample density")
        else:
            other=ax.twinx();other.stairs(a["histogram"],a["bin_edges"],fill=True,alpha=.25,color=COLORS[1]);other.set_ylabel("Sample count",color=fg);other.tick_params(colors=fg)
        ax.plot(a["x"],a["cdf"],color=COLORS[2],ls="--",label="CDF")
RENDERERS={"calculus":calculus,"matrix":matrix,"field":field,"ode":ode,"mandelbrot":fractal,"julia":fractal,
"complex":complex_field,"geometry":geometry,"topology":topology,"probability":probability}
