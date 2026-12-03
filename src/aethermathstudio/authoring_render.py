from .render import COLORS
def formula(fig,ax,r,fg):
    steps=r.metrics["steps"];active=r.metrics["step"];ax.set_axis_off()
    for i,step in enumerate(steps):
        y=.84-i*.74/max(1,len(steps)-1)
        ax.text(.05,y,f"{i+1:02d}",transform=ax.transAxes,color=COLORS[2] if i==active else fg,fontsize=10,va="center")
        ax.text(.13,y,step,transform=ax.transAxes,color=COLORS[0] if i==active else fg,fontsize=11,weight="bold" if i==active else "normal",va="center",parse_math=False)
    ax.text(.05,.01,"Exact rational polynomial equivalence",transform=ax.transAxes,color=fg,fontsize=9)
RENDERERS={"formula":formula}
