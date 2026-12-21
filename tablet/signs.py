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
    for s in [-21,48]:
        for x in (s-1.22,s+1.22):box(x-.078,x+.078,21,21.18,0,6.45,7)
        box(s-1.26,s+1.26,20.93,21.25,3.93,6.45,7)
        panel(s-1.22,s+1.22,21.26,3.97,6.41,24)
        panel(s+1.22,s-1.22,20.92,3.97,6.41,24)
        box(s-1.2,s+1.2,21,21.2,3.08,3.86,5)
    face([p(a,b,.119) for a,b in [(-15,.2),(33,.2),(33,18),(-15,18)]],16)
    for s in range(-14,14,3):box(s,s+.09,12,17,.12,.13,5)
    return True
