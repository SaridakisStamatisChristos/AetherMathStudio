"""Bounded deterministic graph, exact arithmetic and cellular automata."""
from collections import deque
import heapq,math
from typing import Literal
import numpy as np
from pydantic import Field,model_validator,StrictInt
from .schema import Model,Finite,REGISTRY
from .core import SceneResult

class Graph(Model):
    vertices:int=Field(default=6,ge=1,le=500)
    edges:tuple[tuple[StrictInt,StrictInt,Finite],...]=Field(default=(),max_length=10000)
    directed:bool=False
    source:int=Field(default=0,ge=0)
    @model_validator(mode="after")
    def check(self):
        if self.source>=self.vertices:raise ValueError("Source outside graph")
        seen=set()
        for u,v,w in self.edges:
            if not (0<=u<self.vertices and 0<=v<self.vertices) or w<0 or w>1e100:raise ValueError("Invalid graph endpoint or nonnegative weight")
            key=(u,v) if self.directed else tuple(sorted((u,v)))
            if key in seen:raise ValueError("Duplicate edge")
            seen.add(key)
        return self

class Combinatorics(Model):
    mode:Literal["pascal","fibonacci","linear_recurrence"]="pascal"
    terms:int=Field(default=20,ge=1,le=200)
    initial:tuple[StrictInt,StrictInt]=(0,1)
    coefficients:tuple[StrictInt,StrictInt]=(1,1)
    @model_validator(mode="after")
    def check(self):
        if max(map(abs,self.initial+self.coefficients))>10**9:raise ValueError("Integer magnitude limit")
        return self

class Modular(Model):
    a:str=Field(default="17",pattern=r"^-?[0-9]{1,309}$")
    b:str=Field(default="43",pattern=r"^[0-9]{1,309}$")
    exponent:str=Field(default="13",pattern=r"^[0-9]{1,309}$")
    samples:int=Field(default=32,ge=1,le=200)
    @model_validator(mode="after")
    def check(self):
        if int(self.b)<=1:raise ValueError("Modulus must exceed one")
        if max(abs(int(self.a)).bit_length(),int(self.b).bit_length(),int(self.exponent).bit_length())>1024:raise ValueError("Integer bit budget")
        return self

class Cellular(Model):
    width:int=Field(default=32,ge=3,le=256)
    height:int=Field(default=32,ge=3,le=256)
    steps:int=Field(default=30,ge=0,le=1000)
    frame:float=Field(default=1,ge=0,le=1)
    boundary:Literal["torus","dead"]="torus"
    backend:Literal["cpu","native","gpu","auto"]="cpu"
    pattern:Literal["random","blinker","glider","custom"]="glider"
    density:float=Field(default=.25,ge=0,le=1)
    birth:tuple[StrictInt,...]=(3,)
    survival:tuple[StrictInt,...]=(2,3)
    cells:tuple[tuple[StrictInt,StrictInt],...]=Field(default=(),max_length=65536)
    @model_validator(mode="after")
    def check(self):
        if self.width*self.height*(self.steps+1)>10_000_000:raise ValueError("Cellular history budget")
        if any(len(set(r))!=len(r) or any(not 0<=n<=8 for n in r) for r in (self.birth,self.survival)):raise ValueError("Invalid rule")
        if self.pattern=="glider" and min(self.width,self.height)<5:raise ValueError("Glider requires at least 5x5")
        if self.pattern!="custom" and self.cells:raise ValueError("Custom cells require custom pattern")
        if len(set(self.cells))!=len(self.cells) or any(not(0<=y<self.height and 0<=x<self.width) for y,x in self.cells):raise ValueError("Invalid cell")
        return self

def graph(s,cancel):
    m=s.typed_model();n=m.vertices;adj=[[] for _ in range(n)]
    for u,v,w in m.edges:
        adj[u].append((v,w))
        if not m.directed and u!=v:adj[v].append((u,w))
    for a in adj:a.sort()
    bfs=[];seen={m.source};q=deque([m.source])
    while q:
        u=q.popleft();bfs.append(u)
        for v,_ in adj[u]:
            if v not in seen:seen.add(v);q.append(v)
    dfs=[];seen=set();stack=[m.source]
    while stack:
        u=stack.pop()
        if u in seen:continue
        seen.add(u);dfs.append(u);stack.extend(v for v,_ in reversed(adj[u]) if v not in seen)
    dist=np.full(n,np.inf);dist[m.source]=0;parent=np.full(n,-1,dtype=int);heap=[(0.,m.source)]
    while heap:
        if cancel():raise InterruptedError("Cancelled")
        d,u=heapq.heappop(heap)
        if d!=dist[u]:continue
        for v,w in adj[u]:
            if d+w<dist[v]:
                dist[v]=d+w;parent[v]=u;heapq.heappush(heap,(float(dist[v]),v))
    forest=[];total=None
    if not m.directed:
        roots=list(range(n));sizes=[1]*n
        def find(i):
            while roots[i]!=i:roots[i]=roots[roots[i]];i=roots[i]
            return i
        total=0.
        for u,v,w in sorted(m.edges,key=lambda e:(e[2],min(e[0],e[1]),max(e[0],e[1]))):
            a,b=find(u),find(v)
            if a==b:continue
            if sizes[a]<sizes[b]:a,b=b,a
            roots[b]=a;sizes[a]+=sizes[b];forest.append((u,v,w));total+=w
    theta=np.arange(n)*2*np.pi/n;positions=np.column_stack([np.cos(theta),np.sin(theta)])
    return SceneResult(s.kind,s.title,{"positions":positions,"edges":np.asarray(m.edges,dtype=float).reshape(-1,3),"distances":dist,"parents":parent,"bfs":np.array(bfs),"dfs":np.array(dfs),"forest":np.asarray(forest,dtype=float).reshape(-1,3)},"BFS/DFS; Dijkstra nonnegative weights; Kruskal undirected forest",["Unreachable distances are masked; directed graphs have no undirected spanning forest."],{"source":m.source,"directed":m.directed,"reachable":len(bfs),"forest_weight":total,"components":n-len(forest) if not m.directed else None})

def combinatorics(s,cancel):
    m=s.typed_model();n=m.terms
    if m.mode=="pascal":
        rows=[]
        for i in range(n):
            if cancel():raise InterruptedError("Cancelled")
            rows.append([math.comb(i,j) for j in range(i+1)])
        a=np.full((n,n),np.nan)
        for i,row in enumerate(rows):a[i,:len(row)]=[math.log10(v) for v in row]
        return SceneResult(s.kind,s.title,{"log10_coefficients":a},"exact Python binomial integers; log10 visualization",["Exact coefficients are decimal strings in metrics, not floating approximations."],{"last_row":[str(v) for v in rows[-1]],"rows":n})
    vals=list(m.initial if m.mode=="linear_recurrence" else (0,1));p,q=m.coefficients if m.mode=="linear_recurrence" else (1,1)
    while len(vals)<n:vals.append(p*vals[-1]+q*vals[-2])
    vals=vals[:n]
    return SceneResult(s.kind,s.title,{"index":np.arange(n),"signed_log10":np.asarray([math.copysign(math.log10(abs(v)+1),v) if v else 0 for v in vals])},"exact integer recurrence",["Plot uses signed log10(1+|value|)."],{"values":[str(v) for v in vals]})

def modular(s,cancel):
    m=s.typed_model();a,b,e=map(int,(m.a,m.b,m.exponent))
    old,r=a,b;u,v=1,0;p,q=0,1;trace=[]
    while r:
        k=old//r;trace.append((old,r,k));old,r=r,old-k*r;u,v=v,u-k*v;p,q=q,p-k*q
    g=abs(old);u,p=(u,p) if old>=0 else (-u,-p)
    values=[pow(a,i,b) for i in range(m.samples)]
    scale=max(1,b-1)
    return SceneResult(s.kind,s.title,{"exponent":np.arange(m.samples),"normalized_residue":np.array([v/scale for v in values])},"extended Euclidean algorithm and exact modular exponentiation",["Plot normalized by modulus−1; all exact integers are decimal strings."],{"gcd":str(g),"bezout":[str(u),str(p)],"inverse":str(u%b) if g==1 else None,"power":str(pow(a,e,b)),"residues":[str(v) for v in values],"euclidean_steps":len(trace)})

def life_step(a,birth=(3,),survival=(2,3),boundary="torus"):
    n=np.zeros_like(a,dtype=np.uint8)
    if boundary=="torus":
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                if dy or dx:n+=np.roll(a,(dy,dx),(0,1))
    else:
        p=np.pad(a,1);h,w=a.shape
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                if dy or dx:n+=p[1+dy:1+dy+h,1+dx:1+dx+w]
    return np.where(a,np.isin(n,survival),np.isin(n,birth)).astype(np.uint8)

def cellular(s,cancel):
    m=s.typed_model();rng=np.random.Generator(np.random.PCG64(s.seed))
    a=np.zeros((m.height,m.width),np.uint8)
    if m.pattern=="random":a[:]=rng.random(a.shape)<m.density
    elif m.pattern=="blinker":a[m.height//2,m.width//2-1:m.width//2+2]=1
    elif m.pattern=="glider":
        for dy,dx in ((0,1),(1,2),(2,0),(2,1),(2,2)):a[1+dy,1+dx]=1
    else:
        for y,x in m.cells:a[y,x]=1
    from .acceleration import history as evolve
    history,backend,errors=evolve(a,m.steps,m.birth,m.survival,m.boundary,m.backend,cancel)
    j=min(m.steps,int(m.steps*m.frame+.5))
    return SceneResult(s.kind,s.title,{"history":history,"field":history[j],"population":history.sum(axis=(1,2))},"synchronous binary Moore-neighborhood CA",["Toroidal or fixed dead boundary; selected frame is an exact tick.",*errors],{"backend":backend,"requested_backend":m.backend,"tick":j,"birth":list(m.birth),"survival":list(m.survival),"boundary":m.boundary,"alive":int(history[j].sum())})

def aetherlife_checkpoint(scene,result,tick=None):
    """Optional trusted installed AetherLife adapter, never imported from HTTP inputs."""
    from aetherlife.models import initialize
    from aetherlife.storage import checkpoint,restore
    m=scene.typed_model()
    if scene.kind!="cellular":raise ValueError("Cellular scene required")
    hist=result.arrays["history"];i=result.metrics["tick"] if tick is None else tick
    if type(i) is not int or not 0<=i<len(hist):raise ValueError("Invalid tick")
    state=initialize("life",{"width":m.width,"height":m.height,"boundary":m.boundary,"pattern":"empty","birth":list(m.birth),"survival":list(m.survival)},scene.seed)
    state.arrays["field"]=hist[i].copy();state.tick=i
    if i:
        state.extra["births"]=int(((hist[i-1]==0)&(hist[i]==1)).sum())
        state.extra["deaths"]=int(((hist[i-1]==1)&(hist[i]==0)).sum())
    data=checkpoint(state);verified=restore(data)
    if verified.tick!=i or not np.array_equal(verified.arrays["field"],hist[i]):raise RuntimeError("AetherLife checkpoint consumer rejected state")
    return data

REGISTRY.update({"graph":(Graph,(),None),"combinatorics":(Combinatorics,(),None),"modular":(Modular,(),None),"cellular":(Cellular,(),None)})
HANDLERS={"graph":graph,"combinatorics":combinatorics,"modular":modular,"cellular":cellular}
