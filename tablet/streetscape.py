"""Model sports grounds and low hedges along mapped green parcels."""
from pathlib import Path
import math,collections,random
from shapely import Polygon,Point,LineString,STRtree,union_all,prepare
from city import xy,triangles
from network import features
def add(root,d):
    maps=root/'maps/Wien_Sued';sc=root/'Sceneryobjects/Wien_Sued'
    routes={k:LineString([q[:2] for q in r]) for k,r in d['shapes'].items()}
    band=union_all(list(routes.values())).buffer(65)
    prepare(band)
    blocked=[];tiles={};highest=0
    for f in maps.glob('tile*.map'):
        _,x,y=f.stem.split('_');x,y=int(x),int(y);tiles[x,y]=f
        for b in f.read_text('cp1252').split('[object]\n')[1:]:
            a=b.splitlines();highest=max(highest,int(a[2]))
            name=a[1].split('\\')[-1];pt=Point(x*300+float(a[3]),y*300+float(a[4]))
            for tag,r in [('Pkw',2.55),('Baum',.8),('Halt',8),('Ampel',6),('Leuchte',1)]:
                if name.startswith(tag):blocked.append(pt.buffer(r));break
            if name.startswith('Netz'):
                for path in (root/a[1].replace('\\','/')).read_text('cp1252').split('[path]\n')[1:]:
                    u,v,z,deg,rad,l,w,_,kind=map(float,path.splitlines()[:9])
                    X,Y=pt.x+u,pt.y+v;t=math.radians(deg)
                    blocked.append(LineString([(X,Y),(X+l*math.sin(t),Y+l*math.cos(t))]).buffer(3.6 if not kind else 1.15))
    obs=STRtree(blocked)
    parts=collections.defaultdict(list);rng=random.Random(1615)
    counts=collections.Counter()
    def face(pts,k):
        x,y,_=pts[0];tile=int(x//300),int(y//300)
        if tile in tiles:parts[tile].append((pts,k))
    for f in features('FMZKGRUEN2OGD'):
        kind=f['properties']['LAYER']
        if kind not in ('Grünfläche','Sportfeld'):continue
        g=f['geometry']
        for part in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
            rings=[[xy(*p[:2]) for p in r] for r in part]
            poly=Polygon(rings[0],rings[1:])
            if not poly.is_valid or poly.area<42 or not band.intersects(poly):continue
            if kind=='Sportfeld':
                counts[kind]+=1
                for t in triangles(poly):face([(x,y,.017) for x,y in t],1)
                for a,b in zip(rings[0],rings[0][1:]):
                    dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy)
                    if l<.2:continue
                    face([(x+dy*s/l,y-dx*s/l,.023) for (x,y),s in [(a,.06),(b,.06),(b,-.06),(a,-.06)]],2)
                continue
            if poly.area>16000:continue
            inset=poly.buffer(-.85,join_style=2).simplify(.4)
            if inset.is_empty or inset.geom_type!='Polygon':continue
            edges=list(inset.exterior.coords)
            for a,b in zip(edges,edges[1:]):
                l=math.dist(a,b)
                if l<6:continue
                dx,dy=(b[0]-a[0])/l,(b[1]-a[1])/l
                h=rng.uniform(.54,.91)
                for j in range(int(l/2.5)):
                    s=1.25+j*2.5;X,Y=a[0]+s*dx,a[1]+s*dy
                    line=LineString([(X-dx*1.25,Y-dy*1.25),(X+dx*1.25,Y+dy*1.25)])
                    if not band.contains(line) or len(obs.query(line,predicate='dwithin',distance=.55)):continue
                    if 4580<X<4680 and 3490<Y<3610:continue
                    dist=min(g.distance(line) for g in routes.values())
                    if not 6.5<dist<19:continue
                    counts['Hecke']+=1
                    def ring(z,w):
                        return [(X+dx*i+dy*v,Y+dy*i-dx*v,z) for i,v in [(-1.25,w),(1.25,w),(1.25,-w),(-1.25,-w)]]
                    low=ring(.04,.40);top=ring(h+rng.uniform(-.04,.04),.32)
                    face(top,0)
                    for i in range(4):face([low[i-1],low[i],top[i],top[i-1]],0)
    for (x,y),items in sorted(parts.items()):
        vs=[];uv=[];idx=[];mats=[]
        for pts,k in items:
            n=len(vs)
            for u,v,h in pts:
                vs.append(f'{u-300*x:.3f};{h:.3f};{v-300*y:.3f};')
                uv.append(f'{(u+.6*v)/2:.4f};{(v-u*.6+h)/2:.4f};')
            for j in range(2,len(pts)):
                for a,b in [(j,j-1),(j-1,j)]:
                    idx.append(f'3;{n},{n+a},{n+b};');mats.append(str(k))
        def seq(arr):return str(len(arr))+';\n'+',\n'.join(arr)+';\n'
        data='xof 0303txt 0032\nMesh {\n'+seq(vs)+seq(idx)+'MeshTextureCoords {\n'+seq(uv)+'}\nMeshMaterialList {\n3;\n'+seq(mats)
        for col in ['.59;.72;.52','.22;.52;.42','.88;.87;.81']:
            tex=' TextureFilename { "Krone.bmp"; }' if col.startswith('.59') else ''
            data+='Material { '+col+';1.0;; 1.0; 0;0;0;; 0;0;0;;'+tex+' }\n'
        name=f'Gruen_{x}_{y}';highest+=1
        (sc/'model'/(name+'.x')).write_text(data+'}\n}\n',newline='\r\n')
        (sc/(name+'.sco')).write_text('[mesh]\n'+name+'.x\n',newline='\r\n')
        with tiles[x,y].open('a',encoding='cp1252',newline='\r\n') as out:
            out.write(f'\n[object]\n0\nSceneryobjects\\Wien_Sued\\{name}.sco\n{highest}\n0\n0\n0\n0\n0\n0\n0\n\n')
    print(counts,len(parts))
