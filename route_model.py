"""Pure geometry: order visits by straight-line distance (not a navigation mesh)."""
import math
from functools import lru_cache

def dist(a,b):return math.hypot(a[0]-b[0],a[2]-b[2])
def length(points):return sum(dist(a,b) for a,b in zip(points,points[1:]))
def order_route(start,stops,end):
    n=len(stops)
    if n==0:return []
    if n<=11:
        @lru_cache(None)
        def solve(mask,last):
            if mask==(1<<n)-1:return dist(stops[last],end),()
            return min((dist(stops[last],stops[i])+tail,(i,*seq)) for i in range(n) if not mask>>i&1 for tail,seq in [solve(mask|1<<i,i)])
        return list(min((dist(start,stops[i])+tail,(i,*seq)) for i in range(n) for tail,seq in [solve(1<<i,i)])[1])
    todo=set(range(n));seq=[];p=start
    while todo:
        i=min(todo,key=lambda i:(dist(p,stops[i]),i));todo.remove(i);seq.append(i);p=stops[i]
    # improve greedy tour; endpoints remain fixed
    for _ in range(4):
        improved=False
        for i in range(n-1):
            for j in range(i+1,n):
                a=start if i==0 else stops[seq[i-1]]
                b,c=stops[seq[i]],stops[seq[j]]
                d=end if j==n-1 else stops[seq[j+1]]
                if dist(a,c)+dist(b,d)<dist(a,b)+dist(c,d)-1e-8:
                    seq[i:j+1]=reversed(seq[i:j+1]);improved=True
        if not improved:break
    return seq

def project(p,angle):
    a=math.radians(angle);x,z=p[0],p[2]
    return (x*math.cos(a)-z*math.sin(a),-(x*math.sin(a)+z*math.cos(a)))
def rotated_bounds(bounds,angle):
    a,b=bounds
    xy=[project([x,0,z],angle) for x in (a[0],b[0]) for z in (a[1],b[1])]
    return min(x for x,y in xy),min(y for x,y in xy),max(x for x,y in xy),max(y for x,y in xy)

def intersects(a,b,poly):
    # segment intersects polygon or starts/ends inside; x/z only
    a=(a[0],a[2]);b=(b[0],b[2]);poly=[(p[0],p[2]) for p in poly]
    def inside(p):
        x,y=p;inside=False
        for c,d in zip(poly,poly[1:]+poly[:1]):
            if (c[1]>y)!=(d[1]>y) and x<(d[0]-c[0])*(y-c[1])/(d[1]-c[1])+c[0]:inside=not inside
        return inside
    def orientation(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    def overlap(p,q,r,s):
        return max(min(p[0],q[0]),min(r[0],s[0]))<=min(max(p[0],q[0]),max(r[0],s[0])) and max(min(p[1],q[1]),min(r[1],s[1]))<=min(max(p[1],q[1]),max(r[1],s[1]))
    return inside(a) or inside(b) or any(overlap(a,b,c,d) and orientation(a,b,c)*orientation(a,b,d)<=0 and orientation(c,d,a)*orientation(c,d,b)<=0 for c,d in zip(poly,poly[1:]+poly[:1]))

def grid_path(cost,w,h,start,end):
    """A* over approximate raster-derived grid; zero is forbidden."""
    import heapq
    def neighbors(p):
        x,y=p
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            a,b=x+dx,y+dy
            if not (0<=a<w and 0<=b<h and cost[b*w+a]>0):continue
            if dx and dy and (cost[y*w+a]<=0 or cost[b*w+x]<=0):continue
            yield (a,b),math.hypot(dx,dy)*cost[b*w+a]
    def snap(p):
        x,y=p
        candidates=[(a,b) for a in range(max(0,x-3),min(w,x+4)) for b in range(max(0,y-3),min(h,y+4)) if cost[b*w+a]>0]
        return min(candidates,key=lambda q:math.hypot(x-q[0],y-q[1])) if candidates else None
    start,end=snap(start),snap(end)
    if start is None or end is None:return []
    queue=[(0,0,start)];g={start:0};parent={}
    while queue:
        _,d,p=heapq.heappop(queue)
        if d!=g[p]:continue
        if p==end:
            path=[p]
            while p in parent:p=parent[p];path.append(p)
            return list(reversed(path))
        for q,dd in neighbors(p):
            nd=d+dd
            if nd<g.get(q,float('inf')):
                g[q]=nd;parent[q]=p;heapq.heappush(queue,(nd+math.hypot(q[0]-end[0],q[1]-end[1]),nd,q))
    return []
