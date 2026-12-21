"""Fit GTFS stops to the generated kerb, then join pedestrian path endpoints."""
import math
from shapely import Point,LineString,Polygon,STRtree,union_all,prepare,get_parts
from collections import defaultdict

def platforms(d,shapes,paving,face):
    prepare(paving)
    lots=[Polygon(r) for h,r in d['houses']]
    buildings=STRtree(lots)
    placed={}
    for p in d['patterns']:
        g=shapes[p['shape']]
        for sid,dist in zip(p['ids'],p['dist']):
            if sid in placed:continue
            n,x,y=d['stops'][sid]
            # Project locally so a loop does not move the stop to a later pass.
            from shapely.ops import substring
            start=max(0,min(g.length,dist)-32)
            local=substring(g,start,min(g.length,dist+32))
            m=start+local.project(Point(x,y))
            best=None
            for delta in [0]+[k*s for k in range(2,19,2) for s in [-1,1]]:
                at=max(0,min(g.length,m+delta))
                a,b=g.interpolate(max(0,at-4)),g.interpolate(min(g.length,at+4))
                angle=math.atan2(b.x-a.x,b.y-a.y)
                u,v=math.sin(angle),math.cos(angle)
                q=g.interpolate(at)
                for off in (5.0,5.6,6.2,7.0):
                    X,Y=q.x+off*v,q.y-off*u
                    def loc(r,t):return (X+r*v+t*u,Y-r*u+t*v)
                    pad=Polygon([loc(r,t) for r,t in [(-.5,-5.5),(.95,-5.5),(.95,3.5),(-.5,3.5)]])
                    score=abs(delta)+3*(off-5)+80*paving.contains(Point(X,Y))
                    if best and score>=best[0]:continue
                    score+=50*bool(len(buildings.query(pad,predicate='intersects')))
                    score+=3*sum(paving.contains(Point(loc(r,t))) for r in (-.32,.42) for t in [-5,-3,-1,1,3])
                    score+=50*any(math.hypot(X-i,Y-j)<3 for i,j,_,_,_ in placed.values())
                    if not best or score<best[0]:best=score,(X,Y,angle,pad,off)
                if best[0]==0:break
            placed[sid]=best[1]
    return placed

def furnish(placed,paving,face,trees):
    count=0;sheltered=set()
    buildings=[]
    for sid,(X,Y,a,pad,off) in placed.items():
        u,v=math.sin(a),math.cos(a)
        def loc(r,t,h):return (X+r*v+t*u,Y-r*u+t*v,h)
        def box(r,t,z,w,l,h,mat):
            corners=[(r+dr*w/2,t+dt*l/2) for dr,dt in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            for i,c in enumerate(corners):
                e=corners[i-1]
                face([loc(*c,z),loc(*e,z),loc(*e,z+h),loc(*c,z+h)],mat)
            face([loc(*c,z+h) for c in corners],mat)
        # Keep the boarding side clear. Shelter posts stand behind the waiting rows.
        if pad.intersects(paving) or len(trees.query(pad.buffer(.8),predicate='intersects')):continue
        count+=1;sheltered.add(sid)
        face([(*p,.118) for p in list(pad.exterior.coords)[:-1]],1)
        for t in (-4.65,-1.15):
            box(.84,t,.12,.08,.08,2.38,7)
            box(.82,t,.19,.09,.09,.38,7)
        box(.1,-2.9,2.48,1.8,4,.10,7)
        box(-.81,-2.9,2.47,.045,4,.13,8)
        box(.81,-2.9,.55,.31,2.8,.09,9)
        box(.94,-2.9,.67,.06,2.8,.34,9)
        box(.9,-2.9,1.62,.06,3.5,.075,8)
        for t in (-4,-1.8):box(.8,t,.12,.1,.09,.44,7)
        # Ribbed boarding strip and contrasting edge, inside the platform.
        box(-.455,-1,.12,.08,8.94,.008,5)
        for k in range(5):box(-.36+k*.048,-1,.121,.023,8.94,.009,3)
        for t in (-5.35,-4.75,-.72,.05,.82,1.59,2.36,3.13):
            box(.39,t,.119,1.09,.014,.005,3)
        for k in range(6):box(.32,-.32+.065*k,.124,1.12,.032,.006,5)
        # Roof frame, slatted seat, back rails and lighting strip.
        for t in (-4.86,-.94):box(.08,t,2.39,1.74,.06,.09,7)
        box(-.39,-2.9,2.45,.12,3.4,.03,5)
        for t in (-3.48,-2.32):box(.91,t,.14,.045,.045,2.34,7)
        for z in (1.24,1.32):box(.90,-2.9,z,.04,3.45,.027,5)
        for k in range(4):box(.68+.083*k,-2.9,.64,.065,2.78,.024,9)
        for t in (-4.21,-2.9,-1.59):
            box(.73,t,.64,.045,.045,.17,7)
            box(.81,t,.81,.29,.045,.04,7)
    print(count,'shelters')
    return sheltered

def walks(paving,foot,placed,crossings,path):
    lines=[]
    for ring in get_parts(paving.buffer(.9,quad_segs=2).boundary):
        lines.append(ring.simplify(.35))
    lines.extend(foot)
    segments=[LineString([a,b]) for l in lines for a,b in zip(l.coords,list(l.coords)[1:]) if math.dist(a,b)>.05]
    tree=STRtree(segments)
    cuts=defaultdict(set)
    joined=0
    for pt in crossings+[(x,y) for x,y,*_ in placed.values()]:
        p=Point(pt)
        i=tree.nearest(p)
        edge=segments[i]
        m=edge.project(p)
        q=edge.interpolate(m)
        if p.distance(q)>10:continue
        cuts[i].add(m)
        path(pt,q.coords[0],1)
        joined+=1
    for i,e in enumerate(segments):
        prev=e.coords[0]
        for m in sorted(cuts[i]|{e.length}):
            q=e.interpolate(m).coords[0]
            path(prev,q,1)
            prev=q
    print(joined,'of',len(crossings)+len(placed),'sidewalk connections')
