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
    for i in range(2):bmp(tex/f'LED{i}.bmp','8x8','black','fill black point 0,0')
    bmp(tex/'WienBus.bmp','512x256','#004c99',"""fill white font-size 52 text 118,140 'AUTOBUS' font-size 51 text 59,207 'HALTESTELLE' rectangle 42,225 470,232""")
    subprocess.run(['convert','-size','16x16','xc:rgba(132,193,201,0.23)','-depth','8','PNG32:'+str(tex/'Fenster.png')],check=True)
    def mesh(name,faces,materials):
        verts=[];uv=[];indices=[];slots=[]
        for pts,k in faces:
            a=len(verts)
            for x,y,z in pts:
                verts.append(f'{x:.4f};{z:.4f};{y:.4f};')
                if materials[k]=='WienBus.bmp':uv.append(f'{.5+x/.86:.5f};{1-(z-2.25)/.43:.5f};')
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
    box(-.045,.045,-.035,.035,2.1,3.55,0)
    box(-1.04,1.04,-.125,.125,2.81,3.35,1)
    box(-1.06,1.06,-.22,.13,3.35,3.39,0)
    for i in range(2):
        z=3.10-i*.235
        faces.append(flat(-.988,.988,-.137,z,z+.196,2+i))
    faces.append(([(.43*math.cos(j*math.pi/48),-.115,2.25+.43*math.sin(j*math.pi/48)) for j in range(49)],4))
    # Cant the LED panel toward the road, clear of the shelter fascia.
    a=math.radians(53)
    for i,(pts,k) in enumerate(faces):
        if k in (1,2,3) or (k==0 and min(z for x,y,z in pts)>3.3 and max(abs(x) for x,y,z in pts)>1):
            faces[i]=([(x*math.cos(a)+y*math.sin(a),y*math.cos(a)-x*math.sin(a),z+.53) for x,y,z in pts],k)
    mesh('Abfahrt',faces,['.26;.28;.3','.035;.04;.05','LED0.bmp','LED1.bmp','WienBus.bmp'])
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
    for i in range(2):pre+=f'[texttexture_enh]\nzeile{i}\nWS13\n960\n32\n0\n255\n180\n35\n1\n1\n\n'
    common=(sc/'Halt.sco').read_text('cp1252')
    for num,(sid,(name,x,y)) in enumerate(d['stops'].items(),1):
        times=collections.defaultdict(list)
        for p in d['patterns']:
            for j,s in enumerate(p['ids'][:-1]):
                if s==sid:
                    for m,k in p['runs']:
                        minute=round(m+p['profiles'][k][j])
                        times[minute//60].append((minute%60,p['line']))
        art="fill '#bf1535' rectangle 0,0 511,68 fill white font-size 30 text 18,46 'ABFAHRTEN' "
        art+=f"fill '#14253a' font-size {min(28,740//len(name))} text 16,105 '{name}' "
        if not times:art+="font-size 32 text 18,210 'Endstation' "
        for j,h in enumerate(sorted(times)):
            y=144+j*24
            if j%2==0:art+=f"fill '#edf1f4' rectangle 0,{y-18} 511,{y+4} "
            line='  '.join(f'{m:02d}{l}' for m,l in sorted(times[h]))
            art+=f"fill '#bb1133' font-size 17 text 12,{y} '{h%24:02d}' fill '#162633' font-size {min(16,675//len(line))} text 51,{y} '{line}' "
        fname=f'Plan{num}.bmp'
        bmp(tex/fname,'512x768','white',art)
        mesh(f'Plan{num}',[flat(-.209,.209,-.08,1.065,1.675,0)],[fname])
        cfg=pre+common+f'[mesh]\nTafel_{num}.x\n\n[mesh]\nPlan{num}.x\n\n[mesh]\nAbfahrt.x\n\n'
        for i in range(2):cfg+=f'[matl]\nLED{i}.bmp\n0\n[useTextTexture]\n{i}\n\n'
        if sid in sheltered:cfg+='[mesh]\nWarteglas.x\n\n[matl]\nFenster.png\n0\n[matl_alpha]\n2\n\n'
        save(sc/f'Halt_{num}.sco',cfg)
