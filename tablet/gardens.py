import math,random
from shapely import Polygon,Point,LineString,STRtree,union_all,prepare,get_parts
from city import xy,triangles

def enhance(d,trees,face,features):
    rng=random.Random(816)
    trunk=union_all([LineString([q[:2] for q in r]) for r in d['shapes'].values()])
    band=trunk.buffer(48);prepare(band)
    blocked=STRtree([Polygon(t) for t in d['road']+d['walk']]+[Polygon(r) for h,r in d['houses']]+[Point(x,y).buffer(3) for x,y,h in trees]+[Point(x,y).buffer(7) for _,x,y in d['stops'].values()])
    added=[];islands=lawns=0
    for layer in ['FMZKGRUEN2OGD','FMZKVERKEHR1OGD']:
        for f in features(layer):
            kind=f['properties']['LAYER']
            if kind not in ('Grünfläche','Sonstige Grünfläche','Wiese','Verkehrsinsel'):continue
            g=f['geometry']
            for part in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
                rings=[[xy(*p[:2]) for p in r] for r in part]
                p=Polygon(rings[0],rings[1:])
                if p.area<3 or not band.intersects(p) or not p.is_valid:continue
                p=p.simplify(.35)
                if kind=='Verkehrsinsel':
                    if p.distance(trunk)<3.3:continue
                    islands+=1
                    for t in triangles(p):face([(x,y,.128) for x,y in t],1)
                    for a,b in zip(p.exterior.coords,list(p.exterior.coords)[1:]):
                        face([(*a,.025),(*b,.025),(*b,.128),(*a,.128)],3)
                    continue
                if p.area>45000:continue
                lawns+=1
                for t in triangles(p):face([(x,y,.012) for x,y in t],19)
                if p.area<23 or kind=='Wiese':continue
                x,y,u,v=p.bounds
                for _ in range(min(65,1+int(p.area/66))):
                    q=Point(rng.uniform(x,u),rng.uniform(y,v))
                    if not p.contains(q) or not band.contains(q) or len(blocked.query(q,predicate='dwithin',distance=.85)):continue
                    if any(math.hypot(q.x-X,q.y-Y)<5 for X,Y in added):continue
                    trees.append((q.x,q.y,rng.choice([4,8,8,12])))
                    added.append((q.x,q.y))
    print(lawns,'green areas',len(added),'additional trees',islands,'traffic islands')
