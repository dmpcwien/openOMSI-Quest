"""Generate tileable material maps from procedural colour and geometry."""
import numpy as np,math,struct
from city import triangles
from shapely import Polygon
textures={0:'Asphalt',1:'Platten',4:'Dach',16:'Parken',17:'Flachdach',18:'Portal',19:'Wiese'}
for i in range(6):textures[10+i]='Haus'+str(i)
def generate(folder):
    rng=np.random.default_rng(1285)
    n=512
    a=np.zeros((n,n,3))
    def rect(x,y,w,h,c):a[y:y+h,x:x+w]=c
    def save(key,noise):
        grain=rng.normal(size=(n,n,1))*noise
        for m,f in [(32,.35),(8,.39)]:
            grain+=np.repeat(np.repeat(rng.normal(size=(m,m,1)),n//m,axis=0),n//m,axis=1)*noise*f
        rgb=np.clip(a+grain,0,255).astype('uint8')
        raw=rgb[::-1,:,::-1].tobytes()
        (folder/(textures[key]+'.bmp')).write_bytes(struct.pack('<2sIHHIIiiHHIIiiII',b'BM',54+len(raw),0,0,54,40,n,n,1,24,0,len(raw),0,0,0,0)+raw)
    for k,color in [(0,[88,88,87]),(16,[115,113,109]),(17,[119,119,112]),(19,[119,143,78])]:
        a[:]=color
        if k==0:
            for j in range(750):
                x,y=rng.integers(0,n,2);rect(x,y,2,2,rng.integers(44,150))
        save(k,14 if k!=19 else 23)
    a[:]=110
    for j in range(8):
        for i in range(-1,8):rect(64*i+(j%2)*32,64*j,62,62,np.array([177,171,161])+rng.integers(-8,9))
    save(1,9)
    a[:]=[99,56,48]
    for j in range(16):
        for i in range(16):
            rect(i*32,j*32,30,29,[164+rng.integers(-16,17),85,62]);rect(i*32,j*32,4,29,[182,107,81])
    save(4,8)
    for k,wall in enumerate([[225,216,195],[218,205,172],[210,207,199],[199,161,134],[232,229,212],[177,180,167]]):
        a[:]=wall
        for j in range(2):
            y=j*256
            rect(0,y,512,6,np.array(wall)*.78);rect(0,y+6,512,4,np.array(wall)*1.06)
            for i in range(2):
                w=[124,111,160,103,145,164][k];x=i*256+128-w//2
                rect(x-7,y+39,w+14,151,np.array(wall)*1.07)
                rect(x,y+47,w,138,[63,61,57]);rect(x+5,y+51,w-7,133,[226,223,213])
                for b in range(2):
                    xx=x+10+b*(w//2-2)
                    c=np.array([52,71,81])+rng.integers(-24,17)
                    for row in range(120):rect(xx,y+56+row,w//2-13,1,c+(120-row)*.22)
                    rect(xx,y+56,5,120,c+35)
                    if rng.random()<.48:rect(xx+5,y+56,9,120,[163,165,155])
                rect(x+5,y+85,w-8,4,211)
                if rng.random()<.4:
                    for m in range(int(rng.integers(3,27))):rect(x+6,y+52+m*4,w-10,4,172 if m%2 else 189)
                rect(x-6,y+189,w+13,11,np.array(wall)*.66);rect(x-9,y+184,w+17,6,239)
                if k in (2,5):
                    rect(x-15,y+161,w+30,4,66)
                    for t in range(x-15,x+w+15,9):rect(t,y+161,2,30,77)
                    rect(x-17,y+190,w+34,8,194)
        save(10+k,3.8)
    a[:]=[161,157,150]
    for y in range(0,n,32):rect(0,y,n,2,139)
    for x in [30,200,370]:
        rect(x,95,115,417,64);rect(x+8,102,99,390,[51,71,78])
        rect(x+56,99,5,407,151);rect(x+6,176,103,6,189)
        rect(x-6,86,127,11,205)
    save(18,4)
    a[:]=[123,148,77]
    for _ in range(12500):
        x,y=rng.integers(0,n,2)
        rect(x,y,int(rng.integers(2,11)),int(rng.integers(2,9)),np.array([127,152,78])+rng.integers(-61,65))
    textures[20]='Krone'
    save(20,18)
    del textures[20]

def buildings(d,face):
    for j,(h,ring) in enumerate(d['houses']):
        holes=d["interiors"].get(j,[])
        poly=Polygon(ring,holes)
        if not poly.is_valid:continue
        family=poly.area<240 and h<10.5
        col=10+((j*7)%4 if family else j%6)
        for ring in [ring]+holes:
            for i,(x,y) in enumerate(ring):
                u,v=ring[i-1];l=math.hypot(u-x,v-y)
                def wall(z,H,k):face([(x,y,z),(u,v,z),(u,v,H),(x,y,H)],k)
                base=min(3.2,h*.33) if h>=8 and l>8 else .45
                wall(0,base,18 if base>2 else 3)
                wall(base,h-.1,col if l>2 else 2)
                wall(h-.1,h,7)
        if family and not holes and poly.contains(poly.centroid) and poly.area>.92*poly.convex_hull.area:
            for i,(x,y) in enumerate(ring):
                face([(x,y,h),(*ring[i-1],h),(poly.centroid.x,poly.centroid.y,h+min(2,poly.area**.5*.15))],4)
        else:
            for t in triangles(poly):face([(x,y,h) for x,y in t],4 if family else 17)
def uv(pts,mat):
    if mat in range(10,16) or mat==18:
        w=math.dist(pts[0],pts[1]);h=pts[2][2]-pts[0][2]
        u=max(1,round(w/3.3))*.5 if mat!=18 else max(1,round(w/9))
        v=max(1,round(h/3.15))*.5 if mat!=18 else 1
        return [(0,v),(u,v),(u,0),(0,0)]
    size={0:6,1:4.8,4:5,16:6,19:5}.get(mat,8)
    return [(x/size,y/size) for x,y,z in pts]
