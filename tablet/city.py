"""Generate metric geometry for both the Android viewer and map exporter."""
import json,sys,math
from pathlib import Path
from urllib.request import urlretrieve
from shapely import Point,LineString,Polygon,union_all,constrained_delaunay_triangles,prepare
URL='https://data.wien.gv.at/daten/geo?service=WFS&request=GetFeature&version=1.1.0&typeName=ogdwien:FMZKGEBOGD&srsName=EPSG:4326&bbox=16.328,48.131,16.425,48.18,EPSG:4326&outputFormat=json'
def xy(lon,lat):
    return [round((lon-16.325)*74390,2),round((lat-48.135)*111195,2)]
def triangles(poly):
    return [[[round(x,2),round(y,2)] for x,y in list(t.exterior.coords)[:3]] for t in constrained_delaunay_triangles(poly).geoms]
if __name__=='__main__':
    source=Path(sys.argv[1] if len(sys.argv)>1 else 'buildings.json')
    if not source.exists():urlretrieve(URL,source)
    d=json.load(open('routes.json'))
    for k,s in d['shapes'].items():d['shapes'][k]=[xy(x,y)+[m] for x,y,m in s]
    for k,(n,x,y) in d['stops'].items():d['stops'][k]=[n]+xy(x,y)
    lines=union_all([LineString([p[:2] for p in s]) for s in d['shapes'].values()])
    nearby=lines.buffer(110,quad_segs=2).simplify(.4)
    asphalt=lines.buffer(4.3,quad_segs=3).simplify(.12)
    walks=lines.buffer(6,quad_segs=3).difference(asphalt).simplify(.12)
    prepare(nearby)
    d.update(road=triangles(asphalt),walk=triangles(walks),houses=[])
    for f in json.load(open(source))['features']:
        if f['properties']['F_KLASSE']!=11:continue
        g=f['geometry']
        for ring in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
            poly=Polygon([xy(*v[:2]) for v in ring[0]])
            if poly.area<20 or not nearby.intersects(poly):continue
            poly=poly.simplify(.35)
            height=3.2*(1 if poly.area<75 else 2 if poly.area<170 else 3+f['properties']['FMZK_ID']%4)
            d['houses'].append([round(height,1),list(poly.exterior.coords)[:-1]])
    # Keep generated vegetation out of all carriageways and building footprints.
    occupied=union_all([Polygon(r).buffer(0) for h,r in d['houses']]).buffer(1.5)
    corridor=lines.buffer(7.5)
    prepare(occupied)
    prepare(corridor)
    trees={}
    for shape in d['shapes'].values():
        for (x,y,a),(u,v,b) in zip(shape,shape[1:]):
            length=math.hypot(u-x,v-y)
            if length<1 or b<=a:continue
            for j in range(math.ceil(a/24)*24,math.ceil(b),24):
                for sign in (-1,1):
                    tx=x+(u-x)*(j-a)/(b-a)+sign*10*(v-y)/length
                    ty=y+(v-y)*(j-a)/(b-a)-sign*10*(u-x)/length
                    q=Point(tx,ty)
                    if not occupied.intersects(q) and not corridor.intersects(q):
                        trees[round(tx/10),round(ty/10)]=[round(tx,2),round(ty,2)]
    d['trees']=list(trees.values())
    print({k:len(d[k]) for k in ('road','walk','houses')})
    Path('city.js').write_text('const D='+json.dumps(d,ensure_ascii=False,separators=(',',':'))+';',encoding='utf8')
