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
