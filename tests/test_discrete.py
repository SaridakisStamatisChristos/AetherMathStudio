import itertools,math
import numpy as np
import pytest
from aethermathstudio.core import compute_scene
from aethermathstudio.schema import validate_scene
from aethermathstudio.discrete import life_step
def run(kind,model):
    return compute_scene(validate_scene({"id":"test","kind":kind,"title":kind,"model":model}))
def test_graph():
    edges=[[0,1,2],[0,2,5],[1,2,1],[1,3,4],[2,3,1]]
    r=run("graph",{"vertices":5,"edges":edges})
    d=np.full((5,5),np.inf);np.fill_diagonal(d,0)
    for u,v,w in edges:d[u,v]=d[v,u]=w
    for k in range(5):d=np.minimum(d,d[:,k,None]+d[k,None,:])
    np.testing.assert_equal(r.arrays["distances"],d[0])
    # Exhaustive spanning trees on the connected four-vertex subgraph.
    costs=[]
    for es in itertools.combinations(edges,3):
        reached={0}
        for _ in range(4):
            for u,v,w in es:
                if u in reached or v in reached:reached.update((u,v))
        if len(reached)==4:costs.append(sum(w for u,v,w in es))
    assert r.metrics["forest_weight"]==min(costs)==4
    assert r.metrics["components"]==2
    with pytest.raises(ValueError):run("graph",{"vertices":2,"edges":[[0,1,-1]]})
def test_exact():
    r=run("combinatorics",{"terms":51})
    assert int(r.metrics["last_row"][25])==math.comb(50,25)
    r=run("combinatorics",{"mode":"fibonacci","terms":11});assert r.metrics["values"][-1]=="55"
    for a,b in [(17,43),(-17,43),(12,18)]:
        r=run("modular",{"a":str(a),"b":str(b),"exponent":"12345"})
        g=int(r.metrics["gcd"]);u,v=map(int,r.metrics["bezout"])
        assert a*u+b*v==g==math.gcd(a,b)
        assert int(r.metrics["power"])==pow(a,12345,b)
        if g==1:assert a*int(r.metrics["inverse"])%b==1
        else:assert r.metrics["inverse"] is None
def test_cellular():
    r=run("cellular",{"pattern":"blinker","width":9,"height":9,"steps":2,"boundary":"dead"})
    a=r.arrays["history"];np.testing.assert_equal(a[0],a[2]);assert a[1,3:6,4].sum()==3
    r=run("cellular",{"pattern":"glider","width":12,"height":12,"steps":4})
    np.testing.assert_equal(r.arrays["history"][4],np.roll(r.arrays["history"][0],(1,1),(0,1)))
    rng=np.random.default_rng(42);a=rng.integers(0,2,(7,9),dtype=np.uint8)
    for boundary in ("dead","torus"):
        b=np.zeros_like(a)
        for y in range(a.shape[0]):
            for x in range(a.shape[1]):
                n=0
                for dy,dx in itertools.product((-1,0,1),repeat=2):
                    if not (dy or dx):continue
                    yy,xx=y+dy,x+dx
                    if boundary=="torus":n+=int(a[yy%7,xx%9])
                    elif 0<=yy<7 and 0<=xx<9:n+=int(a[yy,xx])
                b[y,x]=n in ((2,3) if a[y,x] else (3,))
        np.testing.assert_equal(life_step(a,boundary=boundary),b)
