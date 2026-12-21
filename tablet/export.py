"""Experimental native map export. Run in a new staging folder."""
import collections,json,math,struct,shutil
from pathlib import Path
from shapely import Polygon
from city import triangles
d=json.loads(Path('city.js').read_text(encoding='utf8')[8:-1])
root=Path('Wien-Sued')
maps=root/'maps/Wien_Sued'
tt=maps/'TTData'
scenery=root/'Sceneryobjects/Wien_Sued'
tt.mkdir(exist_ok=False,parents=True)
(scenery/'model').mkdir(parents=True)
def write(path,s):
    path.write_bytes(s.replace('\n','\r\n').encode('cp1252'))
def block(k,*args):
    return '['+k+']\n'+'\n'.join(map(str,args))+'\n\n'
def cell(x,y):return int(x//300),int(y//300)
cells=collections.defaultdict(list)
mesh=collections.defaultdict(list)
ids={s:i for i,s in enumerate(d['stops'],1)}
serial=1000
def uid():
    global serial
    serial+=1
    return serial
def obj(x,y,file,oid,labels=(),angle=0):
    cells[cell(x,y)].append(block('object',0,'Sceneryobjects\\'+file,oid,round(x%300,3),round(y%300,3),0,angle,0,0,len(labels),*labels))
def face(points,mat):
    x,y,z=points[0]
    mesh[cell(x,y)].append((points,mat))
for layer,h,mat in [('road',.045,0),('walk',.11,1)]:
    for t in d[layer]:face([(x,y,h) for x,y in t],mat)
for h,ring in d['houses']:
    for i,(x,y) in enumerate(ring):
        u,v=ring[i-1]
        face([(x,y,0),(u,v,0),(u,v,h),(x,y,h)],2+i%2)
    poly=Polygon(ring)
    if poly.is_valid:
        for t in triangles(poly):face([(x,y,h) for x,y in t],4)
colors=['0.27;0.29;0.31','0.68;0.67;0.63','0.89;0.82;0.70','0.72;0.72;0.68','0.46;0.31;0.25']
for (tx,ty),faces in mesh.items():
    verts=[];indices=[];materials=[]
    for pts,mat in faces:
        a=len(verts)
        verts.extend(f'{x-300*tx:.3f};{z:.3f};{y-300*ty:.3f};' for x,y,z in pts)
        for k in range(2,len(pts)):
            for b,c in [(a+k-1,a+k),(a+k,a+k-1)]:
                indices.append(f'3;{a},{b},{c};')
                materials.append(str(mat))
    def seq(v):return str(len(v))+';\n'+',\n'.join(v)+';\n'
    model='xof 0303txt 0032\nMesh {\n'+seq(verts)+seq(indices)+'MeshMaterialList {\n5;\n'+seq(materials)
    for col in colors:model+='Material { '+col+';1.0;; 1.0; 0;0;0;; 0;0;0;; }\n'
    name=f'Wien_{tx}_{ty}'
    write(scenery/'model'/(name+'.x'),model+'}\n}\n')
    write(scenery/(name+'.sco'),block('friendlyname',name)+block('mesh',name+'.x'))
    obj(300*tx,300*ty,'Wien_Sued\\'+name+'.sco',uid())
stops=''
groups=collections.Counter()
for sid,(n,x,y) in d['stops'].items():
    obj(x,y,'Generic\\bus_stop.sco',ids[sid],[n,'0','5','10','0','0','0'])
    stops+=block('busstop',n,groups[n],ids[sid],0,0,0)
    groups[n]+=1
write(tt/'Busstops.cfg',stops)
spl=root/'Splines/Wien_Sued'
spl.mkdir(parents=True)
write(spl/'Lane.sli',block('path',0,0,.045,3.2,0))
links={};tours=collections.defaultdict(list);starts={};seen=set()
for j,p in enumerate(d['patterns']):
    line=p['line'];name=f'{line}_{j:02d}'
    s=d['shapes'][p['shape']]
    chain=[]
    for (x,y,_),(u,v,_) in zip(s,s[1:]):
        length=math.hypot(u-x,v-y)
        if length<.01:continue
        angle=math.degrees(math.atan2(u-x,v-y))
        if (x,y,u,v) in seen:continue
        seen.add((x,y,u,v))
        chain.append((uid(),x,y,angle,length,u,v))
    for k,(oid,x,y,angle,length,u,v) in enumerate(chain):
        prev=chain[k-1][0] if k and chain[k-1][5:]==(x,y) else 0
        nxt=chain[k+1][0] if k+1<len(chain) and chain[k+1][1:3]==(u,v) else 0
        cells[cell(x,y)].append(block('spline',0,'Splines\\Wien_Sued\\Lane.sli',oid,prev,nxt,round(x%300,3),.045,round(y%300,3),angle,length,0,0,0,0,0,0,0,0))
    x,y,_=s[0];u,v,_=s[1]
    starts.setdefault(p['ids'][0],(x,y,math.atan2(u-x,v-y)))
    trip=block('trip',name,p['head'].removeprefix('Wien '),line)
    for i,sid in enumerate(p['ids']):
        trip+=block('station_typ2',ids[sid])
        if i:links.setdefault((ids[p['ids'][i-1]],ids[sid]),round(p['dist'][i]-p['dist'][i-1],3))
    for index,times in enumerate(p['profiles']):
        trip+=block('profile',f'P{index}',times[-1])
        for i,m in enumerate(times):trip+=block('profile_man_dep_time',i,m)
    write(tt/(name+'.ttp'),trip)
    tours[line].extend((start,name,profile) for start,profile in p['runs'])
write(tt/'StnLinks.cfg',''.join(block('StnLink',length,a,b,0,0,0,0,0,0) for (a,b),length in links.items()))
for line,runs in tours.items():
    ttl='[userallowed]\n\n'+block('priority',1)
    for i,(start,name,profile) in enumerate(sorted(runs)):
        ttl+=block('newtour',f'{i+1:03d}','Wien',1023)+block('addtrip',name,profile,start)
    write(tt/(line+'.ttl'),ttl)
cfg=block('name','Wien_Sued')+block('friendlyname','Wien Süd - 68A / 68B / 15A')+block('version',14)+block('nextIDCode',serial+1)
cfg+=block('description','Streckenprobe '+d['date']+' - Stadt Wien und Wiener Linien, CC BY 4.0','[end]')
cfg+=block('groundtex','texture\\gras.bmp','texture\\gras_det.bmp',8,20,60)
cfg+='[entrypoints]\n'+str(len(starts))+'\n'
for i,(sid,(x,y,a)) in enumerate(starts.items()):
    cfg+='\n'.join(map(str,[i,0,0,x%300,.25,y%300,0,math.sin(a/2),0,math.cos(a/2),sorted(cells).index(cell(x,y)),d['stops'][sid][0]]))+'\n'
for (tx,ty),content in sorted(cells.items()):
    name=f'tile_{tx}_{ty}.map'
    cfg+='\n'+block('map',tx,ty,name)
    write(maps/name,block('version',14)+''.join(content))
    (maps/(name+'.terrain')).write_bytes(struct.pack('<I',60)+bytes(61*61*4))
write(maps/'global.cfg',cfg)
shutil.copy(Path(__file__).with_name('README.md'),root/'README.md')
shutil.make_archive('Wien-Sued-Map-0.1.0','zip',root)
print(len(cells),'tiles',len(seen),'segments',len(links),'links')
