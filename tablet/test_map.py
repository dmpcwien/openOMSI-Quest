"""Cross-check exported object references and every scheduled trip."""
import json,re
from pathlib import Path
d=json.loads(Path('city.js').read_text(encoding='utf8')[8:-1])
root=Path('Wien-Sued/maps/Wien_Sued')
tt=root/'TTData'
def read(p):return p.read_text(encoding='cp1252')
tiles=re.findall(r'tile_\d+_\d+\.map',read(root/'global.cfg'))
ids=[]
for tile in tiles:
    assert (root/(tile+'.terrain')).stat().st_size==14888
    ids.extend(re.findall(r'\[(?:object|spline)\]\n0\n.*\n(\d+)',read(root/tile)))
assert len(ids)==len(set(ids))
bus=re.findall(r'\[busstop\]\n.*\n\d+\n(\d+)',read(tt/'Busstops.cfg'))
assert set(bus)<=set(ids) and len(bus)==len(d['stops'])
runs=0
for file in tt.glob('*.ttl'):
    for name,i,start in re.findall(r'\[addtrip\]\n(.*)\n(\d+)\n([.\d]+)',read(file)):
        trip=read(tt/(name+'.ttp'))
        p=d['patterns'][int(name.split('_')[1])]
        assert p['line']==file.stem
        assert [float(start),int(i)] in p['runs']
        assert trip.count('[profile]')==len(p['profiles'])
        assert re.findall(r'\[station_typ2\]\n(\d+)',trip)==[bus[list(d['stops']).index(s)] for s in p['ids']]
        runs+=1
assert runs==sum(len(p['runs']) for p in d['patterns'])
assert len({(p['line'],p['direction']) for p in d['patterns']})==6
print('OK',runs,'runs',len(tiles),'tiles',len(ids),'IDs')

# Follow the ordered station links, skipping a shared lane once as in steps_of.
import math,collections
from pathlib import Path
from shapely import LineString,Point
base=Path('Wien-Sued')
m=base/'maps/Wien_Sued'
tt=m/'TTData'
def read(p):return p.read_text('cp1252')
paths={};stops={};links={}
for index,(x,y,file) in enumerate(re.findall(r'\[map\]\n(-?\d+)\n(-?\d+)\n(.*)',read(m/'global.cfg'))):
 for ob in read(m/file).split('[object]\n')[1:]:
  a=ob.splitlines();f=a[1].replace('\\','/');oid=int(a[2]);X=int(x)*300+float(a[3]);Y=int(y)*300+float(a[4])
  if '/Halt_' in f:stops[oid]=(a[10],Point(X,Y))
  if '/Netz_' not in f:continue
  for i,s in enumerate(read(base/f).split('[path]\n')[1:]):
   u,v,z,deg,rad,l,_,_,kind,*_=map(float,s.splitlines()[:12])
   t=math.radians(deg);assert rad==0
   paths[oid,i,index]=((X+u,Y+v),(X+u+l*math.sin(t),Y+v+l*math.cos(t)),kind,l)
for link in read(tt/'StnLinks.cfg').split('[StnLink]\n')[1:]:
 hdr,*entries=link.split('[StnLink_entry]\n');a,b=map(int,hdr.splitlines()[1:3])
 keys=[]
 for e in entries:
  k=tuple(map(int,e.splitlines()[:3]));keys.append(k)
  assert paths[k][2]==0 and abs(paths[k][3]-float(e.splitlines()[3]))<.001
 links[a,b]=keys
counts=collections.Counter();gaps={};dist={};allsteps=0
for f in sorted(tt.glob('*.ttp')):
 ids=list(map(int,re.findall(r'\[station_typ2\]\n(\d+)',read(f))))
 keys=[]
 for a,b in zip(ids,ids[1:]):
  for k in links[a,b]:
   if not keys or keys[-1]!=k:keys.append(k)
 allsteps+=len(keys)
 ds=[math.dist(paths[k][1],paths[l][0]) for k,l in zip(keys,keys[1:])]
 for k,l,d in zip(keys,keys[1:],ds):
  if d>.01:gaps[k,l]=round(d,3)
 route=LineString([p for k in keys for p in paths[k][:2]])
 for i in ids:dist[i]=max(dist.get(i,0),route.distance(stops[i][1]))
 print(f.stem,len(keys),round(max(ds),3),round(route.length),round(max(route.distance(stops[i][1]) for i in ids),2))
for f in tt.glob('*.ttl'):counts[f.stem]=read(f).count('[addtrip]')
print(counts,allsteps,len(gaps),sorted(gaps.items(),key=lambda x:-x[1])[:6])
print([(i,stops[i][0],round(v,1)) for i,v in dist.items() if v>6])
assert not gaps, gaps
assert len(dist)==len(stops) and max(dist.values())<6

# Cross-check exported materials and city model heights.
import csv,struct
scenery=base/'Sceneryobjects/Wien_Sued'
used=set()
for model in (scenery/'model').glob('*.x'):
    txt=read(model)
    used.update(re.findall(r'TextureFilename\s*\{\s*"([^"]+)"',txt))
    if model.stem.startswith('Wien_'):
        assert int(txt.splitlines()[2][:-1])==int(txt.split('MeshTextureCoords {\n')[1].split(';')[0])
for name in used:
    data=(scenery/'texture'/name).read_bytes()
    if name.endswith('.png'):
        assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[25]==6
        import zlib
        offset=8
        while offset<len(data):
            size=struct.unpack_from('>I',data,offset)[0]
            end=offset+8+size
            assert zlib.crc32(data[offset+4:end])==struct.unpack_from('>I',data,end)[0]
            offset=end+4
        assert offset==len(data) and data[-8:-4]==b'IEND'
        continue
    assert data[:2]==b'BM' and struct.unpack_from('<I',data,2)[0]==len(data)
with (base/'Baukoerper.tsv').open(encoding='utf-8-sig') as file:
    rows=list(csv.DictReader(file,delimiter='\t'))
    assert len(rows)>0 and all(abs(float(r['O_KOTE'])-float(r['HOEHE_DGM'])-float(r['Modellhoehe_m']))<.01 for r in rows)
print(len(rows),'building heights checked,',len(used),'textures checked')
