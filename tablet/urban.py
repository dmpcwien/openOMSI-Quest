"""Street surfaces, parking, skyline and street lighting for Vienna South."""
import math,random
from shapely import Point,Polygon,STRtree,LineString,union_all,prepare,get_parts
from city import xy,triangles

def survey(d,features,trunk):
    # LOD1.4 building parts. Heights are relative to the local ground model.
    near=trunk.buffer(115,quad_segs=3);prepare(near)
    lots=[];interiors={};records=[]
    for f in features('FMZKBKMOGD'):
        p=f['properties']
        if p['F_KLASSE']!=11 or p['O_KOTE'] is None or p['HOEHE_DGM'] is None:continue
        h=round(p['O_KOTE']-p['HOEHE_DGM'],2)
        if not 1.4<=h<160:continue
        g=f['geometry']
        for part in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
            rings=[[xy(*pt[:2]) for pt in loop] for loop in part]
            shape=Polygon(rings[0],rings[1:])
            if shape.area<8 or not near.intersects(shape):continue
            for poly in get_parts(shape.buffer(0).simplify(.22)):
                if poly.geom_type!='Polygon' or not poly.is_valid or poly.area<8:continue
                k=len(lots)
                lots.append([h,list(poly.exterior.coords)[:-1]])
                if poly.interiors:interiors[k]=[list(r.coords)[:-1] for r in poly.interiors]
                records.append((k,p['FMZK_ID'],p['BW_GEB_ID'],p['O_KOTE'],p['HOEHE_DGM'],h))
    if not lots:raise ValueError('Missing Vienna building survey')
    d['houses']=lots;d['interiors']=interiors
    from pathlib import Path
    Path('Wien-Sued/Baukoerper.tsv').write_text('Index\tFMZK_ID\tBW_GEB_ID\tO_KOTE\tHOEHE_DGM\tModellhoehe_m\n'+''.join('\t'.join(map(str,row))+'\n' for row in records),encoding='utf-8-sig')
    print(len(lots),'BKM parts',len(interiors),'courtyards',max(h for h,r in lots),'max height')

def streets(d,trunk,paving,pavement,placed,trees,signals,features,obj,uid,face):
    rng=random.Random(68015)
    near=trunk.buffer(56,quad_segs=3);prepare(near)
    lots=[Polygon(r) for h,r in d['houses']]
    park=[];asphalt=[];stone=[]
    for layer,types in [('FMZKVERKEHR1OGD',{'Ruhender Verkehr':park,'Fahrbahn':asphalt,'Private Verkehrsfläche':stone}),('FMZKVERKEHR2OGD',{'Gehsteig':stone,'Gehweg, Radweg':stone,'Befestigte Fläche':stone})]:
        for f in features(layer):
            kind=f['properties']['LAYER']
            if kind not in types:continue
            g=f['geometry']
            if g['type']!='Polygon':continue
            p=Polygon([xy(*pt[:2]) for pt in g['coordinates'][0]])
            if p.area>2 and p.is_valid and near.intersects(p):types[kind].append(p.simplify(.24))
    # Keep surveyed surfaces below the navigable road and passenger paths.
    for polygons,h,mat in [(asphalt,.029,0),(park,.038,16),(stone,.019,1)]:
        for poly in polygons:
            for t in triangles(poly):face([(x,y,h) for x,y in t],mat)
    forbidden=STRtree(lots+[Point(x,y).buffer(.48) for x,y,h in trees]+[Point(x,y).buffer(10) for x,y,*_ in placed.values()]+[c.buffer(10) for c,n in signals.values()])
    count=0; cars=[]
    # Preserve the bus swept width while allowing parking at the outer edge.
    lanes=paving.buffer(-1.0)
    prepare(lanes)
    for poly in park:
        if poly.area<9 or poly.distance(trunk)>33:continue
        r=list(poly.minimum_rotated_rectangle.exterior.coords)
        a,b=max(zip(r,r[1:]),key=lambda e:math.dist(*e))
        l=math.dist(a,b);u,v=(b[0]-a[0])/l,(b[1]-a[1])/l
        c=poly.centroid
        for j in range(int(l/5.15)):
            if rng.random()<.13:continue
            t=(j+.5-int(l/5.15)/2)*5.15
            x,y=c.x+t*u,c.y+t*v
            p=Polygon([(x+r*v+s*u,y-r*u+s*v) for r,s in [(-.93,-2.25),(.93,-2.25),(.93,2.25),(-.93,2.25)]])
            if not poly.contains(Point(x,y)) or lanes.intersects(p) or len(forbidden.query(p,predicate='intersects')):continue
            if any(math.hypot(x-X,y-Y)<4.6 for X,Y in cars):continue
            obj(x,y,'Wien_Sued\\Pkw%d.sco'%rng.randrange(6),uid(),[],math.degrees(math.atan2(u,v))+rng.choice([0,180]))
            count+=1;cars.append((x,y))
    lights=[]
    for ring in get_parts(paving.buffer(.36,quad_segs=2).boundary):
        line=ring.simplify(.3)
        for a,b in zip(line.coords,list(line.coords)[1:]):
            if math.dist(a,b)<.25:continue
            u,v=(b[0]-a[0])/math.dist(a,b),(b[1]-a[1])/math.dist(a,b)
            def corner(p,r,h):return (p[0]+r*v,p[1]-r*u,h)
            # Pale granite edging on the sidewalk.
            face([corner(a,-.08,.114),corner(b,-.08,.114),corner(b,.08,.114),corner(a,.08,.114)],5)
        for m in range(10,int(line.length)-2,32):
            q=line.interpolate(m);x,y=q.x,q.y
            if q.distance(trunk)>14 or len(forbidden.query(q.buffer(.45),predicate='intersects')):continue
            if any(math.hypot(x-i,y-j)<19 for i,j in lights):continue
            if any(math.hypot(x-i,y-j)<2.7 for i,j in cars):continue
            p=trunk.interpolate(trunk.project(q))
            obj(x,y,'Wien_Sued\\Leuchte.sco',uid(),[],math.degrees(math.atan2(p.x-x,p.y-y)))
            lights.append((x,y))
    print(count,'parked vehicles',len(lights),'lamps',len(asphalt),len(park),len(stone),'surface polygons')
