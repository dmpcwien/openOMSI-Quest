"""Laaer-Berg-Strasse near Absbergbruecke. Local coordinates in metres."""
import subprocess,math
from city import triangles
def generate(folder,textures):
    def draw(k,name,colour,art):
        textures[k]=name
        subprocess.run(['convert','-size','512x512','xc:'+colour,'-font','DejaVu-Sans-Bold','-draw',art,'-depth','8','-type','TrueColor','BMP3:'+str(folder/(name+'.bmp'))],check=True)
    draw(24,'MarktLogo','#003982',"""fill '#e52328' circle 256,256 501,256 fill '#ffe126' circle 256,256 492,256
    fill '#003982' font-size 131 text 39,301 'L' text 226,301 'DL'
    fill '#e52328' circle 168,196 190,196 polygon 116,258 162,212 230,280 249,262 259,273 210,322 143,255 127,270""")
    draw(25,'Alu','#e2e0d9',' '.join(f"fill '#938f86' rectangle 0,{i} 511,{i+2} fill white rectangle 0,{i+3} 511,{i+4}" for i in range(0,512,80)))
    draw(26,'Glas','#536977', ' '.join(f"fill 'rgb({85+i//8},{107+i//8},{115+i//8})' rectangle 0,{i} 511,{i+6}" for i in range(0,320,6))+" fill '#33434c' rectangle 0,320 511,511 fill '#98a3a4' rectangle 0,368 511,378 "+' '.join(f"fill '#313943' rectangle {i},0 {i+6},511 fill '#b0b9b9' rectangle {i+6},0 {i+8},511" for i in range(0,512,64)))
def market(poly,h,ring,face):
    main=abs(poly.area-1593)<2 and abs(poly.bounds[0]-4582.88)<.2
    if not main and not (abs(poly.area-84)<1 and abs(poly.bounds[0]-4620.14)<.2):return False
    for a,b in zip(ring,ring[1:]+ring[:1]):
        face([(*a,0),(*b,0),(*b,h),(*a,h)],25)
    for t in triangles(poly):face([(x,y,h) for x,y in t],17)
    if not main:return True
    print('Laaer Berg market',poly.bounds)
    def p(s,r,z):return (4623.94+(-s+r)*.707107,3537.78+(s+r)*.707107,z)
    def panel(a,b,r,z,H,k):face([p(a,r,z),p(b,r,z),p(b,r,H),p(a,r,H)],k)
    def box(a,b,r,R,z,H,k):
        for y in (r,R):panel(a,b,y,z,H,k)
        for x in (a,b):face([p(x,r,z),p(x,R,z),p(x,R,H),p(x,r,H)],k)
        for t in (z,H):face([p(a,r,t),p(b,r,t),p(b,R,t),p(a,R,t)],k)
    box(-15,25.25,.27,.39,.1,5.55,25)
    for s in range(-15,25,4):panel(s,s+.035,.41,.1,5.52,3)
    box(-15,25.25,.25,.5,5.5,5.63,7)
    panel(-14,4,.43,1.9,2.85,26)
    box(13,25,.39,3,.14,3.04,26)
    box(12.8,25.2,.35,3.25,3,3.18,7)
    for i in (13,16,19,22,25):box(i,i+.09,3,3.1,.12,3,5)
    panel(17.7,20,.54,3.2,5.5,24)
    # Site axes follow the facade. Keep sign supports inside the planted strip.
    for s in [-17,48]:
        for x in (s-1.22,s+1.22):box(x-.078,x+.078,16.3,16.48,0,6.45,7)
        box(s-1.26,s+1.26,16.23,16.55,3.93,6.45,7)
        panel(s-1.22,s+1.22,16.56,3.97,6.41,24)
        panel(s+1.22,s-1.22,16.22,3.97,6.41,24)
        box(s-1.2,s+1.2,16.3,16.5,3.08,3.86,5)
    def slab(points,z,k):
        face([p(a,b,z) for a,b in points],k)
    # FMZKVERKEHR1OGD private forecourt and two foot connections.
    slab([(-19.3,7.6),(53.2,8.2),(53.2,13.3),(-19.3,12.7)],.064,0)
    slab([(-15,.4),(25.3,.4),(25.3,8.1),(-15,7.7)],.072,1)
    slab([(25.3,1.8),(53.2,1.8),(53.2,8.2),(25.3,8.1)],.057,16)
    for a,b,c,d in [(-19.3,1.4,12.7,17.8),(2.3,36.2,12.8,18),(37.2,51,13.2,18.3)]:
        slab([(a,c),(b,c),(b,d),(a,d)],.082,19)
        for y in (c,d):box(a,b,y,y+.12,.02,.145,3)
    for a in (1.42,36.29):
        slab([(a,12.5),(a+.9,12.5),(a+1,19),(a+.1,19)],.116,1)
    for i in range(10):
        x=26+2.8*i
        box(x,x+.085,2.4,7.55,.059,.069,5)
    # Pedestrian approach, metal hoops and short safety bollards.
    for i in range(8):
        x=15.55+i*.9
        slab([(x,8.2),(x+.46,8.2),(x+.46,12.85),(x,12.85)],.087,5)
    for x in (14.9,16.6,21.6,23.3):
        box(x,x+.13,6.9,7.03,.07,.95,7)
        box(x-.01,x+.14,6.89,7.04,.74,.84,5)
    for x in (6,7,8,9,10):
        for y in (4.4,5.55):box(x,x+.055,y,y+.055,.072,.87,3)
        box(x,x+.055,4.4,5.605,.86,.92,3)
    # Sliding doors with a pair of contrast strips and projecting canopy.
    for x in (16.9,19,21.1):box(x,x+.08,3.11,3.18,.08,2.7,7)
    for z in (1.08,1.45):box(16.9,21.18,3.18,3.21,z,z+.055,5)
    box(16.6,21.5,3.1,4.55,2.68,2.81,7)
    return True

def parked_cars(obj,uid):
    for i,k in [(0,3),(1,4),(3,1),(5,0),(6,2),(8,5)]:
        s,r=27.4+i*2.8,5
        obj(4623.94+(-s+r)*.707107,3537.78+(s+r)*.707107,
            'Wien_Sued\\Pkw%d.sco'%k,uid(),[],45+180*(i%2))
