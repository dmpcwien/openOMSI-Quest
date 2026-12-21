"""Generate native paths on GTFS shapes, cross streets and walking paths."""
import json, math, collections
from pathlib import Path
from urllib.request import urlretrieve
from shapely import Point, LineString, union_all, prepare, get_parts
from city import xy, URL, triangles

def features(layer):
    fn=Path(layer)
    if not fn.exists():
        url=URL.replace('FMZKGEBOGD',layer)
        urlretrieve(url,fn)
    return json.loads(fn.read_text(encoding='utf8'))['features']

def network(d, scenery, obj, uid, write, block, face, cell):
    shapes={k:LineString([q[:2] for q in r]) for k,r in d['shapes'].items()}
    trunk=union_all(list(shapes.values()))
    close=trunk.buffer(82,quad_segs=3)
    prepare(close)
    signals={}
    for layer in ['AMPELOGD','AKUSTISCHEAMPELOGD']:
        for f in features(layer):
            row=f['properties']
            pt=Point(xy(*f['geometry']['coordinates']))
            if not close.contains(pt) or row['ANL_TYPE'] not in ['Verkehrslichtsignalanlage','geregelter Fußgängerübergang']: continue
            if trunk.distance(pt)<=25:signals[row['ANL_NR']]=(pt,row['KREUZUNG'])
    roads=[];foot=[]
    for f in features('STRASSENGRAPHOGD'):
        r=f['properties']
        if f['geometry']['type']!='LineString' or r['FOW'] not in (2,3,4,14,15) or r['LEVELINTERMEDIATE'] not in (0,None):continue
        g=LineString([xy(*v[:2]) for v in f['geometry']['coordinates']])
        if not close.intersects(g):continue
        for line in get_parts(g.intersection(close)):
            if line.geom_type=='LineString' and line.length>5:
                (foot if r['FOW'] in [14,15] else roads).append(line.simplify(.25))
    paving=union_all([trunk.buffer(4.3,quad_segs=3),union_all(roads).buffer(3.55,quad_segs=3)]).simplify(.12)
    pavement=union_all([paving.buffer(1.7,quad_segs=3),union_all(foot).buffer(1.25,quad_segs=2)]).difference(paving).simplify(.09)
    d['road']=triangles(paving)
    d['walk']=triangles(pavement)
    outside=paving.buffer(.7)
    prepare(outside)
    trees=[]
    for f in features('BAUMKATOGD'):
        x,y=xy(*f['geometry']['coordinates'])
        if close.contains(Point(x,y)) and not outside.contains(Point(x,y)):
            trees.append((x,y,min(16,(f['properties']['BAUMHOEHE'] or 2)*4)))
    groups={}; lamps=[];used=set();axes={};route_paths={};segments={};sidewalks=[]
    def group(key,x,y):
        if key not in groups:groups[key]=(uid(),x,y,[])
        return groups[key]
    def path(a,b,kind=0,controller=None,phase=None):
        x,y=a;u,v=b
        length=math.dist(a,b)
        if length<.025:return
        if controller:
            c=signals[controller][0]
            oid,X,Y,parts=group(controller,c.x,c.y)
        else:
            tile=cell(x,y)
            oid,X,Y,parts=group(tile,tile[0]*300+150,tile[1]*300+150)
        info=(oid,len(parts),cell(X,Y),round(length,4))
        payload=block('path',round(x-X,5),round(y-Y,5),.11 if kind else .045,math.degrees(math.atan2(u-x,v-y)),0,length,0,0,kind,1.4 if kind else 3.1,2 if kind else 0,0)
        if phase is not None:payload+=block('use_traffic_light',phase)
        parts.append(payload)
        return info
    def mark(a,b,width,height=.065):
        x,y=a;u,v=b
        l=max(.01,math.dist(a,b));dx=(v-y)*width/2/l;dy=(x-u)*width/2/l
        face([(x-dx,y-dy,height),(u-dx,v-dy,height),(u+dx,v+dy,height),(x+dx,y+dy,height)],5)
    def vehicle(a,b):
        if (a,b) in segments:return segments[a,b]
        w=LineString([a,b]);l=w.length
        if l<.05:return []
        angle=math.atan2(b[0]-a[0],b[1]-a[1])
        dx,dy=math.sin(angle),math.cos(angle)
        events=[]
        for key,(c,n) in signals.items():
            along=(c.x-a[0])*dx+(c.y-a[1])*dy
            off=abs((c.x-a[0])*dy-(c.y-a[1])*dx)
            if 0<=along-9<l and off<10:
                events.append((along-9,key))
        refs=[];start=0.
        for at,key in sorted(events):
            # Reject sub-minimum signal fragments before emitting the approach.
            # Otherwise the tail below repeats that approach from its start.
            if at<start or l-at<.03:continue
            if at-start<.03:at=start
            base=axes.setdefault(key,angle)
            phase=0 if abs(math.cos(angle-base))>.71 else 1
            q=(a[0]+dx*at,a[1]+dy*at)
            if at>start:refs.append(path((a[0]+dx*start,a[1]+dy*start),q))
            end=min(l,at+16)
            if l-end<.03:end=l
            refs.append(path(q,(a[0]+dx*end,a[1]+dy*end),0,key,phase))
            start=end
            identity=(key,angle)
            if any(k==key and abs(math.remainder(angle-a,2*math.pi))<.55 for k,a in used):continue
            used.add(identity)
            def local(s,t):return (q[0]+s*dy+t*dx,q[1]-s*dx+t*dy)
            lamps.append((key,*local(3.15,1),phase,math.degrees(angle)))
            mark(local(-1.5,0),local(1.5,0),.28)
            for i in range(-5,5):mark(local(i*.85,1.4),local(i*.85,3.8),.42)
            sidewalks.extend([local(-5.1,2.6),local(5.1,2.6)])
            path(local(-5.1,2.6),local(5.1,2.6),1,key,1-phase)
        if l-start>=.03:refs.append(path((a[0]+dx*start,a[1]+dy*start),b))
        segments[a,b]=[v for v in refs if v]
        return segments[a,b]
    # The service alignment is a centerline. Move all directions to the right,
    # sharing a single offset at each bend so consecutive lane ends coincide.
    def shifted(coords,dist):
        out=[]
        for i,(x,y) in enumerate(coords):
            a=coords[max(0,i-1)];b=coords[min(i+1,len(coords)-1)]
            l=max(.1,math.dist(a,b))
            out.append((round(x+dist*(b[1]-a[1])/l,3),round(y-dist*(b[0]-a[0])/l,3)))
        return out
    from platforms import platforms,walks,furnish
    from shapely import STRtree,Polygon
    from urban import survey,streets
    survey(d,features,trunk)
    placed=platforms(d,shapes,paving,face)
    obstacles=STRtree([Polygon(r) for h,r in d['houses']]+[Point(x,y) for x,y,h in trees])
    streets(d,trunk,paving,pavement,placed,trees,signals,features,obj,uid,face)
    d['sheltered']=furnish(placed,paving,face,obstacles)
    for sid,(X,Y,a,pad,off) in placed.items():
        d['stops'][sid][1:]=[X,Y]
    headings={s:v[2] for s,v in placed.items()}
    for p in d['patterns']:
        k=p['shape'];raw=d['shapes'][k];g=shapes[k]
        if k not in route_paths:
            pts=shifted(list(g.coords),1.55)
            route_paths[k]=[(s[2],t[2],vehicle(a,b)) for s,t,a,b in zip(raw,raw[1:],pts,pts[1:])]
    # Keep transverse roads through the junction and remove parallel duplicates.
    mask=trunk.buffer(4.1,quad_segs=2)
    for g in roads:
        if g.difference(mask).length<5:continue
        coords=list(g.coords)
        for arr in [coords,coords[::-1]]:
            pts=shifted(arr,1.5)
            for a,b in zip(pts,pts[1:]):vehicle(a,b)
    # Broken centre markings stop short of signalised crossings.
    marked=set()
    for shape in shapes.values():
        for m in range(3,int(shape.length)-3,9):
            pt=shape.interpolate(m)
            token=(round(pt.x/6),round(pt.y/6))
            if token in marked or any(pt.distance(c)<13 for c,n in signals.values()):continue
            marked.add(token)
            mark(pt.coords[0],shape.interpolate(m+3).coords[0],.13)
    # Derive the pedestrian network from the actual pavement outline.
    walks(paving,foot,placed,sidewalks,path)
    listing=[]
    for key,(oid,x,y,paths) in groups.items():
        name=f'Netz_{oid}.sco';data=''
        if key in signals:
            listing.append((key,signals[key][1],x,y))
            data=block('traffic_lights_group',72)
            for direction,program in [('A',[(3,2),(6,29),(9,3),(0,38)]),('B',[(0,36),(3,2),(6,29),(9,3),(0,2)])]:
                data+=block('traffic_light',direction)+''.join(block('phase',*s) for s in program)
        write(scenery/name,data+''.join(paths))
        obj(x,y,'Wien_Sued\\'+name,oid)
    for key,x,y,phase,angle in lamps:
        obj(x,y,'Wien_Sued\\Ampel.sco',uid(),[phase],angle,groups[key][0])
    write(scenery/'Standorte.tsv','Anlage\tKreuzung\tX\tY\n'+''.join('\t'.join(map(str,row))+'\n' for row in listing))
    print(len(listing),'controllers',len(lamps),'heads',len(trees),'trees',sum(len(g[3]) for g in groups.values()),'paths')
    return route_paths,headings,trees
