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
        # Seamless low frequency colour variation on paving, lawns and stucco.
        if key in (0,1,16,19,20) or 10<=key<=15:
            patch=np.random.default_rng(815+key)
            for size,scale in [(4,1),(16,.56),(64,.34)]:
                field=patch.normal(size=(size,size))
                pos=np.arange(n)*size/n
                ix=pos.astype(int);weight=pos-ix
                row=field[:,ix]*(1-weight)+field[:,(ix+1)%size]*weight
                tint=row[ix]*(1-weight[:,None])+row[(ix+1)%size]*weight[:,None]
                amount={0:6,1:5,16:6,19:19,20:27}.get(key,4)
                grain[:,:,0]+=tint*amount*scale
            if key==19:a[:,:,0]+=tint*14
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
        for yy in range(108,489):
            reflection=max(0,1-abs(yy-180)/142)
            rect(x+10,yy,94,1,np.array([35,48,54])+reflection*np.array([67,72,78]))
        for j in range(6):
            rect(x+11+15*j,210+(j%3)*15,15,88,[59+j*2,74+j*2,83+j*2])
        rect(x+9,301,96,185,[48,58,60])
        rect(x+9,452,96,35,111)
        rect(x+10,181,4,270,153)
        rect(x+56,99,5,392,151);rect(x+6,176,103,6,189)
        if x==200:
            rect(x+47,289,4,63,212);rect(x+64,289,4,63,212)
            rect(x-20,274,12,39,68)
            for j in range(5):rect(x-18,278+6*j,8,2,193)
            rect(x+22,200,22,32,[225,220,195])
        else:
            for j in range(8):rect(x+11,186+5*j,94,3,155)
            rect(x+8,371,99,8,139)
        rect(x+56,99,5,407,151);rect(x+6,176,103,6,189)
        rect(x-6,86,127,11,205)
    save(18,4)
    for k,tint in enumerate(([115,45,38],[38,84,78],[65,75,97])):
        textures[21+k]='Sockel'+str(k)
        a[:]=[188,181,163]
        for y in range(0,512,44):rect(0,y,512,3,141)
        rect(0,469,512,43,89)
        for x in (18,195,365):
            w=133 if x==365 else 150
            rect(x-5,98,w+10,373,109)
            rect(x,103,w,365,45)
            for y in range(108,457):
                rect(x+6,y,w-12,1,np.array([87,109,120])-(y-108)*.14)
            for b in range(7):
                rect(x+8+b*16,243-rng.integers(10,65),14,83,[72,86,92])
            rect(x+6,280,w-12,109,[48,58,60])
            for b in range(5):
                ht=int(rng.integers(18,58))
                rect(x+10+22*b,374-ht,17,ht,[159,147,121])
            rect(x+5,375,w-10,8,157)
            rect(x+w//2,108,5,349,38)
            rect(x+3,166,w-6,7,43)
            if x!=365:rect(x+3,397,w-6,61,tint)
            else:rect(x+49,276,4,50,218)
        rect(6,29,500,83,tint)
        rect(6,110,500,12,68)
        rect(6,32,500,4,195)
        for b in range(4):rect(26+b*8,50,4,42,220)
        save(21+k,3)

    a[:]=[123,148,77]
    for _ in range(12500):
        x,y=rng.integers(0,n,2)
        rect(x,y,int(rng.integers(2,11)),int(rng.integers(2,9)),np.array([127,152,78])+rng.integers(-61,65))
    textures[20]='Krone'
    save(20,18)
    del textures[20]
    import signs
    signs.generate(folder,textures)

def buildings(d,face):
    import signs
    from network import features
    from city import xy
    from shapely import Point,LineString,STRtree
    from collections import Counter
    counts=Counter();placements=[]
    dates=[];locations=[]
    for f in features('GEBAEUDEINFOOGD'):
        year=f['properties']['BAUJAHR']
        if year and str(year).isdigit() and 1200<int(year)<2030:
            locations.append(Point(xy(*f['geometry']['coordinates'][:2])))
            dates.append(int(year))
    index=STRtree(locations)
    roads=STRtree([LineString([q[:2] for q in s]) for s in d['shapes'].values()])
    dated=balconies=ridges=0
    def panel(a,b,z,H,k):
        face([(*a,z),(*b,z),(*b,H),(*a,H)],k)
    for j,(h,ring) in enumerate(d['houses']):
        holes=d["interiors"].get(j,[])
        poly=Polygon(ring,holes)
        if not poly.is_valid:continue
        exterior=ring
        if signs.market(poly,h,ring,face):continue
        years=[dates[i] for i in index.query(poly,predicate="contains")]
        dated+=bool(years)
        historic=bool(years) and min(years)<1946
        family=poly.area<240 and h<10.5
        col=10+((j*7)%4 if family else j%6)
        if historic:col=10+j%2
        for ring in [ring]+holes:
            for i,(x,y) in enumerate(ring):
                u,v=ring[i-1];l=math.hypot(u-x,v-y)
                def wall(z,H,k):face([(x,y,z),(u,v,z),(u,v,H),(x,y,H)],k)
                base=min(3.2,h*.33) if h>=8 and l>8 else .45
                wall(0,base,(21+j%3 if j%4==0 else 18) if base>2 else 3)
                wall(base,h-.1,col if l>2 else 2)
                wall(h-.1,h,7)
                if l<6 or h<5 or ring is not exterior:continue
                mid=Point((x+u)/2,(y+v)/2)
                road=roads.geometries[roads.nearest(mid)]
                dist=road.distance(mid)
                if not 5.7<dist<31:continue
                dx,dy=(u-x)/l,(v-y)/l
                nx,ny=dy,-dx
                if poly.contains(Point(mid.x+nx*.08,mid.y+ny*.08)):nx,ny=-nx,-ny
                foot=road.interpolate(road.project(mid))
                if (foot.x-mid.x)*nx+(foot.y-mid.y)*ny<.42*dist:continue
                def pt(t,r):return (mid.x+t*dx+r*nx,mid.y+t*dy+r*ny)
                def ledge(t,w,r,z,height,k):
                    a,b,c,e=pt(t-w/2,0),pt(t+w/2,0),pt(t+w/2,r),pt(t-w/2,r)
                    panel(c,e,z,z+height,k)
                    panel(a,e,z,z+height,k);panel(b,c,z,z+height,k)
                    for H in (z,z+height):face([(*q,H) for q in (a,b,c,e)],k)
                ledge(0,l,.24,h-.21,.19,3)
                floors=max(1,round((h-.1-base)/3.15))
                if base>2:ledge(0,l,.21,base-.12,.15,5)
                if base>2 and j%4==0:
                    ledge(0,l*.96,.58,base-.68,.105,8 if j%3==0 else 7)
                if historic:
                    for m in range(1,min(7,floors)):
                        ledge(0,l,.13,base+m*(h-.1-base)/floors,.12,5)
                elif l>10 and h>8 and dist>7 and j%3!=0:
                    bays=max(1,round(l/3.3))
                    for bay in range(1,bays,4):
                        t=((bay+.5)/bays-.5)*l
                        for m in range(0,min(8,floors)):
                            z=base+m*(h-.1-base)/floors
                            if z<2.8:continue
                            balconies+=1
                            ledge(t,2.95,1.04,z,.16,3)
                            for a,b in [(pt(t-1.42,0),pt(t-1.42,1)),(pt(t+1.42,0),pt(t+1.42,1)),(pt(t-1.42,1),pt(t+1.42,1))]:
                                panel(a,b,z+.16,z+.89,6);panel(a,b,z+.89,z+.99,7)
        if family and not holes and poly.contains(poly.centroid) and poly.area>.92*poly.convex_hull.area:
            r=list(poly.minimum_rotated_rectangle.exterior.coords)
            a,b=max(zip(r,r[1:]),key=lambda ab:math.dist(*ab))
            L=math.dist(a,b);width=poly.area/L
            dx,dy=(b[0]-a[0])/L,(b[1]-a[1])/L
            half=max(0,(L-width)*.40)
            cx,cy=poly.centroid.coords[0]
            def tip(sign):return (cx+sign*dx*half,cy+sign*dy*half,h+min(2.6,width*.29))
            if half>.35:ridges+=1
            for i,(x,y) in enumerate(exterior):
                u,v=exterior[i-1]
                def end(x,y):return 1 if (x-cx)*dx+(y-cy)*dy>=0 else -1
                s,t=end(x,y),end(u,v)
                face([(x,y,h),(u,v,h),tip(t)],4)
                if s!=t and half>.01:face([(x,y,h),tip(t),tip(s)],4)
        else:
            for t in triangles(poly):face([(x,y,h) for x,y in t],4 if family else 17)
    print("ads",sorted(counts.items()))
    from pathlib import Path
    Path("placements.tsv").write_text("".join("\t".join(map(str,row))+"\n" for row in placements))
    print(dated,'dated parts',balconies,'balconies',ridges,'roof ridges')
def uv(pts,mat):
    if mat>=24:return [(0,1),(1,1),(1,0),(0,0)]
    if mat in range(10,16) or mat in (18,21,22,23):
        w=math.dist(pts[0],pts[1]);h=pts[2][2]-pts[0][2]
        u=max(1,round(w/3.3))*.5 if mat<18 else max(1,round(w/9))
        v=max(1,round(h/3.15))*.5 if mat<18 else 1
        return [(0,v),(u,v),(u,0),(0,0)]
    size={0:6,1:4.8,4:5,16:6,19:5}.get(mat,8)
    return [(x/size,y/size) for x,y,z in pts]
