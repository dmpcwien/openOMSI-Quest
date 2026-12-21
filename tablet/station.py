"""Generate stop furniture and two-row live displays in the exported map."""
from pathlib import Path
import math,subprocess,json,collections,shutil
def save(p,s):p.write_bytes(s.replace('\n','\r\n').encode('cp1252'))
def bmp(p,size,bg,art):
    subprocess.run(['convert','-size',size,'xc:'+bg,'-font','DejaVu-Sans-Bold','-draw',art,'-type','TrueColor','-depth','8','BMP3:'+str(p)],check=True)
def generate(root,d,sheltered):
    sc=root/'Sceneryobjects/Wien_Sued';tex=sc/'texture';model=sc/'model'
    fonts=root/'Fonts';fonts.mkdir(exist_ok=True)
    for ext in ['osc','txt']:
        name='anzeige.'+ext
        shutil.copy(Path(__file__).with_name(name),sc/name)
    oft='[newfont]\nWS13\nWS13.bmp\nWS13.bmp\n32\n0\n'
    art="fill white font-size 23 "
    for i,c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,:/-()+ÄÖÜäöüß'):
        x,y=i%16*24,i//16*32
        oft+=f'[char]\n{c}\n{x}\n{x+24}\n{y}\n'
        art+=f"text {x+1},{y+24} '{c}' "
    save(fonts/'WS13.oft',oft)
    bmp(fonts/'WS13.bmp','384x160','black',art)
    for i in range(6):bmp(tex/f'LED{i}.bmp','8x8','black','fill black point 0,0')
    def label(x,y,size,s,colour='#191f28',angle=0):
        return f" push graphic-context translate {x},{y} rotate {angle} fill '{colour}' font-size {size} text-anchor middle text 0,0 '{s}' pop graphic-context "
    navy='#162b4c'
    art="fill '#fbfaf2' circle 384,384 384,41 "
    for i,c in enumerate('AUTOBUS'):
        deg=(i-3)*14;a=math.radians(deg)
        art+=label(384+252*math.sin(a),384-252*math.cos(a),77,c,angle=deg)
    art+="fill '#d3292e' polygon 322,215 369,179 422,179 401,195 449,195 414,219 fill '#879297' polygon 319,242 350,221 442,221 400,251 354,251 373,242 fill white rectangle 374,204 395,232 fill '#d32830' rectangle 377,207 392,228 fill white rectangle 383,206 386,229 rectangle 377,214 392,217 "
    art+=label(384,343,72,'HALTESTELLE')
    bmp(tex/'WienBus.bmp','768x384',navy,art)
    bmp(tex/'WienH.bmp','192x192','#faf9ee',"fill '#238458' circle 96,96 96,3 fill '#f7e352' circle 96,96 96,17 "+label(96,148,142,'H','#238458'))
    bmp(tex/'WienMast.bmp','128x896','#c41d29',"fill white rectangle 5,0 9,895 "+label(29,448,85,'WIENER LINIEN','white',90))
    bmp(tex/'Kopf.bmp','768x64','#22232a',label(81,46,35,'Linie','white')+label(530,46,34,'Abfahrt in Minuten','white'))
    for code in ('15A','68A','68B'):
        bmp(tex/(code+'.bmp'),'192x192','#f9f9f4',label(96,124,75,code))
    subprocess.run(['convert','-size','16x16','xc:rgba(132,193,201,0.23)','-depth','8','PNG32:'+str(tex/'Fenster.png')],check=True)
    def mesh(name,faces,materials):
        verts=[];uv=[];indices=[];slots=[]
        for pts,k in faces:
            a=len(verts)
            for x,y,z in pts:
                if name.startswith('Abfahrt'):
                    angle=math.radians(54)
                    U,V=x*math.cos(angle)+y*math.sin(angle),y*math.cos(angle)-x*math.sin(angle)
                else:U,V=x,y
                if name.startswith(('Abfahrt','Plan')):V+=1.45
                verts.append(f'{U:.4f};{z:.4f};{V:.4f};')
                if materials[k]=='WienBus.bmp':uv.append(f'{.5+(x+.5)/.9:.5f};{1-(z-2.90)/.45:.5f};')
                elif k==16 and len(pts)>4:uv.append(f'{.5+(x+.31)/.236:.5f};{.5-(z-2.708)/.236:.5f};')
                else:uv.append(('0;1;','1;1;','1;0;','0;0;')[(len(verts)-1-a)%4])
            for i in range(2,len(pts)):
                for j,l in [(i-1,i),(i,i-1)]:
                    indices.append(f'3;{a},{a+j},{a+l};');slots.append(str(k))
        def seq(v):return str(len(v))+';\n'+',\n'.join(v)+';\n'
        data='xof 0303txt 0032\nMesh {\n'+seq(verts)+seq(indices)+'MeshTextureCoords {\n'+seq(uv)+'}\nMeshMaterialList {\n'+str(len(materials))+';\n'+seq(slots)
        for c in materials:
            color,texture=(c,'') if ';' in c else ('1;1;1',' TextureFilename { "'+c+'"; }')
            data+='Material { '+color+';1.0;; 1.0; 0;0;0;; 0;0;0;;'+texture+' }\n'
        save(model/(name+'.x'),data+'}\n}\n')
    faces=[]
    def box(x,X,y,Y,z,Z,k):
        r=[(x,y),(X,y),(X,Y),(x,Y)]
        for i,p in enumerate(r):
            q=r[i-1];faces.append(( [(*p,z),(*q,z),(*q,Z),(*p,Z)],k))
        for h in (z,Z):faces.append(( [(*p,h) for p in r],k))
    def flat(x,X,y,z,Z,k):return ([(x,y,z),(X,y,z),(X,y,Z),(x,y,Z)],k)
    def post(num,name,lines,classic):
        faces.clear()
        mats=['.74;.045;.1','.075;.085;.105']+[f'LED{i}.bmp' for i in range(6)]+['WienBus.bmp','WienH.bmp','WienMast.bmp','Kopf.bmp',f'Tafel_{num}.bmp','.09;.17;.30','.96;.96;.92','.55;.56;.57']+[c+'.bmp' for c in lines]
        bmp(tex/f'Tafel_{num}.bmp','768x144','#f9f9f5',label(384,83,min(67,1070//len(name)),name)+label(52,133,25,sid.split(':')[2]))
        box(-.104,.104,-.098,.098,.08,3.37,13 if classic else 0)
        box(-.113,-.103,-.101,.095,.15,3.34,14)
        box(.095,1.49,-.091,.108,2.38,3.17,0)
        box(.116,1.469,-.11,-.09,2.405,3.15,1)
        faces.append(flat(.15,1.43,-.115,3.012,3.123,11))
        for i in range(2):
            z=2.753-i*.261
            for j,(a,b) in enumerate([(.164,.396),(.426,1.224),(1.24,1.421)]):
                faces.append(flat(a,b,-.119,z,z+.185,2+3*i+j))
        box(.1,1.48,-.065,.064,2.108,2.37,14)
        faces.append(flat(.107,1.473,-.07,2.11,2.366,12))
        if not classic:
            faces.append(flat(-.1,.1,-.101,2.32,3.355,10))
            faces.append(flat(-.424,-.108,-.075,2.09,2.406,9))
            for j,c in enumerate(lines):
                z=1.745+.19*j
                faces.append(flat(-.097,.097,-.106,z,z+.188,16+j))
        else:
            box(-.95,-.045,-.065,.065,2.224,2.265,13)
            for y in (-.066,.066):
                faces.append(( [(-.5+.45*math.cos(j*math.pi/48),y,2.26+.45*math.sin(j*math.pi/48)) for j in range(49)],8))
            for j in range(48):
                faces.append(( [(-.5+.45*math.cos(k*math.pi/48),y,2.26+.45*math.sin(k*math.pi/48)) for k,y in [(j,-.066),(j+1,-.066),(j+1,.066),(j,.066)]],13))
            faces.append(([(-.77,.01,2.63),(-.23,.01,2.63),(-.397,.01,2.966),(-.603,.01,2.966)],14))
            faces.append(flat(-.61,-.39,-.02,2.77,2.99,9))
            faces.append(flat(-.69,-.31,-.025,2.699,2.77,12))
            box(-.34,.04,-.102,-.081,2.05,2.087,15)
            faces.append(( [(-.31+.118*math.cos(j*math.pi/24),-.11,2.068+.118*math.sin(j*math.pi/24)) for j in range(48)],16))
        # Lift the equipment clear of the roof in the approaching driver's sightline.
        faces[:]=[([(x,y,z+.64 if z>1 else z) for x,y,z in pts],k) for pts,k in faces]
        mesh('Abfahrt'+str(num),faces,mats)
    faces=[]
    for a,b in [(-4.60,-3.51),(-3.45,-2.35),(-2.29,-1.2)]:
        faces.append(([(.902,a,.23),(.902,b,.23),(.902,b,2.41),(.902,a,2.41)],0))
    faces.append(flat(-.4,.84,-4.67,.24,2.39,0))
    for z in [1.23,1.31]:box(-.4,.84,-4.68,-4.665,z,z+.032,1)
    box(-.43,-.38,-4.70,-4.64,.12,2.47,2)
    box(.835,.89,-3.36,-2.44,1.08,2.31,2)
    faces.append(([(.83,-2.47,1.11),(.83,-3.33,1.11),(.83,-3.33,2.28),(.83,-2.47,2.28)],3))
    bmp(tex/'Netz.bmp','384x512','#102d44',"""fill '#ec3644' rectangle 0,0 383,103 fill white font-size 50 text 24,68 'WIEN SÜD' font-size 35 text 22,165 '15A' text 22,279 '68A' text 22,395 '68B' font-size 22 text 22,201 'Meidling – Enkplatz' text 22,315 'Reumannplatz – Laaer Berg' text 22,431 'Reumannplatz – Oberlaa'""")
    mesh('Warteglas',faces,['Fenster.png','.97;.97;.97','.15;.17;.19','Netz.bmp'])
    pre='[stringvarnamelist]\n1\nanzeige.txt\n\n[script]\n1\nanzeige.osc\n\n'
    for i in range(2):
        for key,width,align in [('linie',84,0),('ziel',640,1),('zeit',72,2)]:
            pre+=f'[texttexture_enh]\n{key}{i}\nWS13\n{width}\n32\n0\n255\n211\n48\n{align}\n1\n\n'
    classic_count=0
    common=(sc/'Halt.sco').read_text('cp1252')
    for num,(sid,(name,x,y)) in enumerate(d['stops'].items(),1):
        times=collections.defaultdict(list)
        for p in d['patterns']:
            for j,s in enumerate(p['ids'][:-1]):
                if s==sid:
                    for m,k in p['runs']:
                        minute=round(m+p['profiles'][k][j])
                        times[minute//60].append((minute%60,p['line']))
        lines=sorted({p['line'] for p in d['patterns'] if sid in p['ids']})
        width=456/len(lines)
        art="fill '#bb1133' rectangle 0,0 511,61 "+label(256,43,32,'ABFAHRTEN','white')
        art+=label(256,97,min(30,718//len(name)),name)
        art+="fill '#132c44' rectangle 0,112 511,148 "+label(24,138,20,'Std','white')
        for col,code in enumerate(lines):
            art+=label(51+(col+.5)*width,138,24,code,'white')
        if not times:art+=label(256,254,36,'Endstation')
        rows=[]
        capacity=int(width//25)
        for h in sorted(times):
            groups=[[f'{m:02d}' for m,l in sorted(times[h]) if l==code] for code in lines]
            for offset in range(0,max(map(len,groups)),capacity):
                rows.append((h,offset,[' '.join(g[offset:offset+capacity]) for g in groups]))
        step=min(27,584//max(1,len(rows)))
        assert step>=12
        for j,(h,offset,groups) in enumerate(rows):
            y=148+(j+1)*step-4
            if h%2==0:art+=f"fill '#e6eef4' rectangle 0,{y-step+5} 511,{y+4} "
            if offset==0:art+=label(24,y,min(step-3,18),f'{h%24:02d}','#bb1133')
            for col,mins in enumerate(groups):
                if mins:art+=label(51+(col+.5)*width,y,min(step-2,14),mins)
        art+=label(256,754,15,'Wien Süd   /   '+sid+'   /   21.12.2026')
        fname=f'Plan{num}.bmp'
        bmp(tex/fname,'512x768','white',art)
        mesh(f'Plan{num}',[flat(-.209,.209,-.08,1.065,1.675,0)],[fname])
        classic=len(lines)==1 and name not in ('Oberlaa','Laaer Berg','Meidling, Schedifkaplatz','Enkplatz/Grillgasse','Altes Landgut')
        classic_count+=classic
        post(num,name,lines,classic)
        (model/f'Tafel_{num}.x').unlink(missing_ok=True)
        cfg=pre+common+f'[mesh]\nPlan{num}.x\n\n[mesh]\nAbfahrt{num}.x\n\n'
        for i in range(6):cfg+=f'[matl]\nLED{i}.bmp\n0\n[useTextTexture]\n{i}\n\n'
        if sid in sheltered:cfg+='[mesh]\nWarteglas.x\n\n[matl]\nFenster.png\n0\n[matl_alpha]\n2\n\n'
        save(sc/f'Halt_{num}.sco',cfg)
    print(classic_count,'classic stops')
