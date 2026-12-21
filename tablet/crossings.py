"""Draw the city's crosswalk polygons on the drivable portion of the map."""
import math
from city import xy,triangles
from shapely import Polygon,STRtree,Point,get_parts

def paint(d,mesh,face,features):
    roads=STRtree([Polygon(t) for t in d['road']])
    surveyed=[]
    for f in features('FMZKVERKEHR1OGD'):
        if f['properties']['LAYER']!='Zebrastreifen':continue
        g=f['geometry']
        for part in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
            p=Polygon([xy(*v[:2]) for v in part[0]])
            if p.area<3 or not p.is_valid:continue
            r=list(p.minimum_rotated_rectangle.exterior.coords)
            a,b=max(zip(r,r[1:]),key=lambda e:math.dist(*e))
            l=math.dist(a,b)
            u,v=(b[0]-a[0])/l,(b[1]-a[1])/l
            c=p.centroid
            pieces=[]
            for j in range(int(l/.9)):
                t=(j+.5-int(l/.9)/2)*.9
                stripe=p.intersection(Polygon([(c.x+(t+s)*u+w*v,c.y+(t+s)*v-w*u) for s,w in [(-.23,-4),(.23,-4),(.23,4),(-.23,4)]]))
                for i in roads.query(stripe,predicate='intersects'):
                    for poly in get_parts(stripe.intersection(roads.geometries[i])):
                        if poly.area>.01:pieces.append(poly)
            if sum(q.area for q in pieces)>.19*p.area:surveyed.append((p,pieces))
    idx=STRtree([p for p,_ in surveyed])
    def keep(item):
        pts,k=item
        if k!=5 or pts[0][2]!=.065:return True
        poly=Polygon([v[:2] for v in pts])
        if abs(poly.area-1.008)<.01:
            return not len(idx.query(poly.centroid,predicate='dwithin',distance=6))
        if poly.area<.5:return not len(idx.query(poly,predicate='dwithin',distance=1))
        return True
    for tile in mesh:mesh[tile]=list(filter(keep,mesh[tile]))
    for p,pieces in surveyed:
        for poly in pieces:
            for t in triangles(poly):face([(x,y,.071) for x,y in t],5)
    print(len(surveyed),'surveyed crossings')
