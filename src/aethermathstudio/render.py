"""Single Figure/Agg renderer; receives computed arrays, never expressions."""
import io,threading
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from .schema import RenderSpec
LOCK=threading.RLock()
THEMES={"midnight":("#101827","#e2e8f0","#263448",10),
        "paper":("#ffffff","#202938","#d4dbe2",10),
        "chalkboard":("#142b23","#e8f1de","#385549",11),
        "cinematic":("#11131f","#f4f4f7","#38394d",14)}
COLORS=["#20b8c5","#a78bfa","#f59e42","#61b77e","#e879a5","#4f83e0","#b6a849","#e45454"]
EXTRA_RENDERERS={}
def draw_panel(fig,result,view,slot,scale):
    bg,fg,grid,base_fs=THEMES[view.theme]
    fs=base_fs*scale
    previous_axes=list(fig.axes)
    k=result.kind;a=result.arrays
    is3=k in ("surface_3d","parametric_surface","parametric_3d","geometry_surface","seam") or (k=="ode" and "z" in a) or (k=="matrix" and len(a["vector"])==3)
    ax=fig.add_subplot(*slot,projection="3d" if is3 else None,facecolor=bg)
    ax.set_title(result.title,color=fg,fontsize=fs+4*scale,pad=14*scale,parse_math=False)
    ax.tick_params(colors=fg,labelsize=fs)
    for spine in ax.spines.values():spine.set_color(grid)
    ax.xaxis.label.set_color(fg);ax.yaxis.label.set_color(fg)
    ax.set_xlabel("x",fontsize=fs);ax.set_ylabel("y",fontsize=fs)
    if is3:
        ax.set_zlabel("z",color=fg,fontsize=fs);ax.view_init(view.elevation,view.azimuth)
        for axis in (ax.xaxis,ax.yaxis,ax.zaxis):axis.set_pane_color((0.5,0.5,0.5,0.08))
    if view.grid:ax.grid(True,color=grid,alpha=.55)
    else:ax.grid(False)
    if k=="function_2d":
        for j,key in enumerate(q for q in a if q.startswith("y")):
            expr=result.manifest.get("expressions",[])
            label=expr[j] if j<len(expr) else f"f{j+1}(x)"
            label=label[:60]+("…" if len(label)>60 else "")
            ax.plot(a["x"],a[key],color=COLORS[j],lw=1.8,label=label)
    elif k=="sweep_comparison":
        for j,label in enumerate(result.metrics["labels"]):ax.plot(a["x"],a["y"+str(j)],"o-",color=COLORS[j%len(COLORS)],label=label)
        if not result.metrics["labels"]:ax.text(.5,.5,"No finite scalar metrics",transform=ax.transAxes,color=fg,ha="center")
        ax.set_xlabel(result.metrics["parameter"]);ax.set_ylabel("Recorded metric (native units)")
    elif k in ("parametric_2d","parametric_3d","polar"):
        ax.plot(*(a[q] for q in "xyz" if q in a),color=COLORS[0],lw=1.8)
        if not is3:ax.set_aspect("equal",adjustable="box")
    elif k=="implicit_2d":
        z=np.ma.masked_invalid(a["z"])
        if z.count() and z.min()<=result.metrics["level"]<=z.max():
            ax.contour(a["x"],a["y"],z,levels=[result.metrics["level"]],colors=[COLORS[0]],corner_mask=False)
        else:ax.text(.5,.5,"No sampled contour",transform=ax.transAxes,color=fg,ha="center")
        ax.set_aspect("equal",adjustable="box")
    elif k in ("surface_3d","parametric_surface","geometry_surface","seam"):
        ax.plot_surface(a["x"],a["y"],a["z"],cmap="viridis",linewidth=0,antialiased=True,rcount=160,ccount=160)
    else:
        from .science_render import RENDERERS
        from .advanced_render import RENDERERS as advanced_renderers
        from .topology_render import RENDERERS as topology_renderers
        from .pde_render import RENDERERS as pde_renderers
        from .discrete_render import RENDERERS as discrete_renderers
        from .authoring_render import RENDERERS as authoring_renderers
        (RENDERERS|advanced_renderers|topology_renderers|pde_renderers|discrete_renderers|authoring_renderers)[k](fig,ax,result,fg)
    if view.equal or k=="geometry_surface":
        if is3:
            if all(q in a for q in "xyz"):
                spans=[float(np.ptp(a[q][np.isfinite(a[q])])) if np.isfinite(a[q]).any() else 1 for q in "xyz"]
                ax.set_box_aspect([max(s,1e-12) for s in spans])
            else:ax.set_box_aspect((1,1,1))
        else:ax.set_aspect("equal",adjustable="box")
    if view.legend:
        handles,labels=ax.get_legend_handles_labels()
        if handles:ax.legend(handles,labels,facecolor=bg,labelcolor=fg,edgecolor=grid,fontsize=fs)
    if not view.axes:ax.set_axis_off()
    if view.annotation_index:
        (ax.text2D if is3 else ax.text)(.5,.015,view.annotations[view.annotation_index-1],transform=ax.transAxes,color=fg,ha="center",va="bottom",fontsize=fs,parse_math=False,bbox={"facecolor":bg,"alpha":.8,"edgecolor":grid})
    for axis in [x for x in fig.axes if x not in previous_axes]:
        axis.tick_params(axis="both",which="both",colors=fg,labelsize=fs)
        axis.xaxis.label.set_fontsize(fs);axis.yaxis.label.set_fontsize(fs)
        for line in axis.lines:line.set_linewidth(line.get_linewidth()*scale)
        for text in axis.texts:text.set_parse_math(False)
        legend=axis.get_legend()
        if legend:
            for text in legend.get_texts():text.set_parse_math(False)

def render_scene(result,view,spec=None,format="png"):
    spec=spec or RenderSpec()
    if format not in ("png","svg","pdf"):raise ValueError("Unsupported figure format")
    with LOCK:
        bg,fg,grid,base_fs=THEMES[view.theme]
        scale=max(.7,min(spec.width/1000,spec.height/620))*100/spec.dpi
        fig=Figure(figsize=(spec.width/spec.dpi,spec.height/spec.dpi),dpi=spec.dpi,facecolor=bg,layout="constrained")
        FigureCanvasAgg(fig)
        if result.kind=="panels":
            cols=result.metrics["columns"];rows=(len(result.children)+cols-1)//cols
            fig.suptitle(result.title,color=fg,fontsize=16*scale,parse_math=False)
            for i,(child,child_view) in enumerate(result.children):
                draw_panel(fig,child,child_view,(rows,cols,i+1),scale/max(rows,cols)**.5)
        elif result.kind=="extension":
            child,child_view=result.children[0];draw_panel(fig,child,child_view,(111,),scale)
            fig.suptitle(result.title,color=fg,fontsize=14*scale,parse_math=False)
        else:draw_panel(fig,result,view,(111,),scale)
        buf=io.BytesIO()
        fig.savefig(buf,format=format,dpi=spec.dpi,transparent=spec.transparent,facecolor=bg)
        fig.clear()
        return buf.getvalue()
