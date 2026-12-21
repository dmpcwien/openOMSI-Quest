import math,collections
def geometry(scenery,write,block,trees,obj,uid):
    def box(x,y,z,w,l,h,mat):
        ring=[(x+u*w/2,y+v*l/2) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        for i,a in enumerate(ring):
            b=ring[i-1]
            yield ([(*a,z),(*b,z),(*b,z+h),(*a,z+h)],mat)
        yield ([(*p,z+h) for p in ring],mat)
    def model(name,faces,colors):
        verts=[];indices=[];materials=[];coords=[]
        for pts,mat in faces:
            a=len(verts)
            coords.extend(f"{(x+.5*y)/3:.4f};{(z+.3*y)/3:.4f};" for x,y,z in pts)
            verts.extend(f'{x:.3f};{z:.3f};{y:.3f};' for x,y,z in pts)
            for k in range(2,len(pts)):
                for b,c in [(a+k-1,a+k),(a+k,a+k-1)]:
                    indices.append(f'3;{a},{b},{c};')
                    materials.append(str(mat))
        def seq(v):return str(len(v))+';\n'+',\n'.join(v)+';\n'
        s='xof 0303txt 0032\nMesh {\n'+seq(verts)+seq(indices)+'MeshTextureCoords {\n'+seq(coords)+'}\nMeshMaterialList {\n'+str(len(colors))+';\n'+seq(materials)
        for i,col in enumerate(colors):
            tex=''
            if name.startswith('Baum') and i:
                col=';'.join([str([0,.52,.71,.86,1.0][i])]*3)
                tex=' TextureFilename { "Krone.bmp"; }'
            s+='Material { '+col+';1.0;; 1.0; 0;0;0;; 0;0;0;;'+tex+' }\n'
        write(scenery/'model'/(name+'.x'),s+'}\n}\n')
        return block('mesh',name+'.x')
    pole=list(box(0,0,0,.11,.11,2.4,0))+list(box(0,0,2.35,.43,.29,1.12,1))
    pole+=list(box(0,0,.04,.18,.18,.43,0))
    for z in (2.56,2.91,3.26):
        pole.append(([(.144*math.cos(j*math.pi/10),-.152,z+.144*math.sin(j*math.pi/10)) for j in range(20)],2))
        for j in range(10):
            pole.append(([(.158*math.cos(k*math.pi/10),y,z+.158*math.sin(k*math.pi/10)) for k,y in ((j,-.15),(j+1,-.15),(j+1,-.32),(j,-.32))],1))
    lamp='[trafficlight]\n\n'+model('Mast',pole,['.39;.41;.38','.05;.06;.06','.18;.19;.19'])
    for i,(channel,c) in enumerate([('red','1;.03;.01'),('yellow','1;.72;0'),('green','.02;1;.32')]):
        circle=[(.14*math.cos(j*math.pi/6),-.16,3.26-i*.35+.14*math.sin(j*math.pi/6)) for j in range(12)]
        lamp+=model(channel,[(circle,0)],[c])+block('visible',channel,1)
    write(scenery/'Ampel.sco',lamp)
    marker=list(box(0,0,0,.065,.065,2.9,0))
    for rad,y,mat in [(.37,-.048,2),(.315,-.057,1)]:
        marker.append(([(rad*math.sin(j*math.pi/16),y,2.63+rad*math.cos(j*math.pi/16)) for j in range(32)],mat))
    for x in [-.12,.12]:marker+=list(box(x,-.069,2.45,.065,.014,.36,2))
    marker+=list(box(0,-.069,2.605,.26,.014,.055,2))
    marker+=list(box(0,0,1.04,.46,.085,.67,0))+list(box(0,-.046,1.06,.424,.012,.63,1))
    marker+=list(box(0,-.055,1.605,.41,.01,.068,2))
    for row in range(14):
        marker+=list(box(0,-.06,1.12+row*.033,.36,.01,.007,0))
    for x in [-.12,.02,.15]:marker+=list(box(x,-.06,1.12,.008,.01,.45,0))
    marker+=list(box(.69,0,.13,.067,.067,1.05,0))
    marker+=list(box(.69,-.15,.42,.38,.32,.56,3))+list(box(.69,-.15,1.065,.4,.34,.08,3))
    marker+=list(box(.69,-.315,.73,.11,.015,.11,1))
    write(scenery/'Halt.sco','[busstop]\n\n'+block('passengercabin','Warten.cfg')+model('Haltestelle',marker,['.3;.32;.36','1;1;.98','.82;.06;.08','1;.35;.045']))
    write(scenery/'Warten.cfg',''.join(block('passpos',x,y,.11,0,270) for x in [-.32,.42] for y in [-5,-4,-3,-2,-1,1,2,3]))
    import random
    rng=random.Random(938)
    for h in [4,8,12,16]:
        for variant in range(2):
            faces=list(box(0,0,0,.03*h,.03*h,h*.63,0))
            for i in range(13):
                angle=2.4*i
                r=h*rng.uniform(.09,.22) if i else 0
                x,y=r*math.cos(angle),r*math.sin(angle)
                z=h*(.77 if not i else rng.uniform(.53,.81))
                size=h*(.25 if not i else rng.uniform(.12,.2))
                rows=[]
                for dz,rad in [(-1,.18),(-.38,.9),(.33,1),(.98,.21)]:
                    row=[]
                    for k in range(7):
                        a=k*math.tau/7+angle
                        rr=rad*size*rng.uniform(.75,1.26)
                        row.append((x+math.sin(a)*rr,y+math.cos(a)*rr,z+(dz+rng.uniform(-.13,.13))*size))
                    rows.append(row)
                for j in range(3):
                    for k in range(7):
                        faces.append(([rows[j][k-1],rows[j][k],rows[j+1][k],rows[j+1][k-1]],1+j+rng.randrange(2)))
                faces.extend([(rows[-1],4),(rows[0],1)])
            name='Baum%d_%d'%(h,variant)
            write(scenery/(name+'.sco'),model(name,faces,['.29;.23;.17','.15;.24;.10','.22;.33;.13','.30;.43;.16','.41;.52;.21']))
    for x,y,h in trees:obj(x,y,f'Wien_Sued\\Baum{max(4,h)}_{rng.randrange(2)}.sco',uid(),[],rng.randrange(360))
    lamp=list(box(0,0,.04,.13,.13,7.6,0))+list(box(0,0,.06,.22,.22,.76,0))
    lamp+=list(box(0,.84,7.52,.1,1.78,.09,0))+list(box(0,1.8,7.45,.38,.95,.18,0))+list(box(0,1.8,7.41,.32,.82,.04,1))
    write(scenery/'Leuchte.sco',model('Leuchte',lamp,['.36;.38;.38','.94;.93;.82']))
    for i,paint in enumerate(['.77;.77;.75','.21;.28;.36','.63;.12;.10','.23;.23;.24','.91;.89;.85','.44;.49;.52']):
        car=list(box(0,0,.32,1.76,4.27,.62,0))
        def ring(w,front,rear,z):return [(-w,-rear,z),(w,-rear,z),(w,front,z),(-w,front,z)]
        base=ring(.84,1.14,1.72,.94);top=ring(.7,.47,1.37,1.48+i%2*.12)
        car.append((top,0))
        for j in range(4):car.append(([base[j-1],base[j],top[j],top[j-1]],1))
        for s in (-1,1):
            car+=list(box(s*.78,-.34,.94,.06,.09,.55,2))
            car+=list(box(s*.65,-2.14,.65,.38,.03,.19,3))+list(box(s*.63,2.14,.63,.4,.03,.18,4))
            car+=list(box(s*.93,.81,.94,.19,.15,.13,0))
            car+=list(box(0,s*2.15,.42,.49,.025,.13,4))
            for y in [-1.4,1.36]:
                for rad,x,k in [(.33,.9,2),(.19,.915,5)]:
                    car.append(([(s*x,y+rad*math.cos(t*math.pi/6),.37+rad*math.sin(t*math.pi/6)) for t in range(12)],k))
        # Distinct bumpers, radiator grille, door seams and tyre tread.
        for end in (-1,1):
            car+=list(box(0,end*2.138,.32,1.71,.045,.086,2))
            car+=list(box(0,end*2.14,.86,1.66,.018,.032,5))
        for row in range(4):car+=list(box(0,2.14,.59+row*.054,.84,.022,.043,2))
        for side in (-1,1):
            car+=list(box(side*.883,-.3,.42,.012,.014,.5,2))
            car+=list(box(side*.884,0,.37,.017,3.98,.058,2))
            for y in (-1.22,-.13):car+=list(box(side*.893,y,.82,.026,.172,.037,5))
            for y in (-1.4,1.36):
                for t in range(12):
                    car.append(([(side*x,y+.33*math.cos(k*math.pi/6),.37+.33*math.sin(k*math.pi/6)) for x,k in ((.9,t),(.66,t),(.66,t+1),(.9,t+1))],2))
                car.append(([(side*.92,y+.067*math.cos(t*math.pi/4),.37+.067*math.sin(t*math.pi/4)) for t in range(8)],2))
        name='Pkw'+str(i)
        write(scenery/(name+'.sco'),model(name,car,[paint,'.18;.24;.28','.10;.10;.11','.8;.05;.025','.95;.95;.87','.57;.59;.6']))

def operations(d,root,maps,write,block):
    (root/'HOFs').mkdir()
    names=sorted({s[0] for s in d['stops'].values()})
    dest={p['head'].removeprefix('Wien ') for p in d['patterns']}
    codes={s:i+101 for i,s in enumerate(sorted(dest))}
    hof='stringcount_terminus\n6\nstringcount_busstop\n4\n\n'+block('name','Wien_Sued')+block('global_strings',3,'Wien_Sued','Wien_Sued','Wien_Sued')
    for s,i in codes.items():hof+=block('addterminus',i,s,s,s.upper(),'','',s,s)
    for s in names:hof+=block('addbusstop',s,s,s.upper(),s,s)
    counter=collections.Counter()
    refs=['Linie\tRoute\tZielcode\tStart\tZiel']
    for p in d['patterns']:
        line=p['line'];number=int(line[:-1]);counter[number]+=1
        stations=[d['stops'][sid][0] for sid in p['ids']]
        target=p['head'].removeprefix('Wien ')
        code=number*100+counter[number]
        hof+=block('infosystem_trip',code,line+' -> '+target,codes[target],line)
        hof+=block('infosystem_busstop_list',len(stations),*stations)
        refs.append(f'{line}\t{code}\t{codes[target]}\t{stations[0]}\t{target}')
    write(root/'HOFs/Wien_Sued.hof',hof)
    write(root/'Linien.tsv','\n'.join(refs))
    folder=root/'Vehicles/Announcements/Wien_Sued'
    folder.mkdir(parents=True)
    (folder/'Zuordnung.tsv').write_text('Halt\tDatei\n'+''.join(s+'\t'+s.replace('/','_')+'.wav\n' for s in names),encoding='utf-8-sig')
    cars=[('VW_Golf_2\\AI_VW_Golf_2.bus',7),('VW_T3\\VW_T3_Van.ovh',2),('VW_T3\\VW_T3_Transporter.ovh',1)]
    ai='[aigroup_2]\nNormalCars\n\n'+''.join(f'Vehicles\\{f}\t{w}\n' for f,w in cars)+'[end]\n\n'
    ai+='[aigroup_depot]\nWien\nWien_Sued\n\n[aigroup_depot_typgroup_2]\nVehicles\\MAN_SD202\\MAN_D92.bus\n'+''.join(f'{n}\n' for n in range(3701,3741))+'[end]\n'
    write(maps/'ailists.cfg',ai)
    cfg=block('standarddepot','Wien_Sued')+'[bus_transport]\n\n'
    for hr,car,pax in [(0,.25,.18),(4,.15,.13),(6,.65,.76),(8,1,1.1),(10,.6,.51),(14,.74,.87),(17,1,1),(20,.52,.52),(23,.26,.26),(24,.25,.18)]:
        cfg+=block('trafficdensity_road',hr,car)+block('trafficdensity_passenger',hr,pax)
    return cfg

def boards(d,scenery,write,block):
    from subprocess import run
    (scenery/'texture').mkdir()
    common=(scenery/'Halt.sco').read_text(encoding='cp1252')
    for i,(sid,(name,x,y)) in enumerate(d['stops'].items(),1):
        targets=collections.defaultdict(collections.Counter)
        serving=set()
        for pattern in d['patterns']:
            if sid not in pattern['ids']:continue
            line=pattern['line']
            serving.add(line)
            if sid in pattern['ids'][:-1]:
                targets[line][pattern['head'].removeprefix('Wien ')]+=len(pattern['runs'])
        groups=collections.defaultdict(list)
        for line in sorted(serving):
            dest=targets[line].most_common(1)[0][0] if targets[line] else 'Endstation'
            groups[dest].append(line)
        directions='    '.join('/'.join(ls)+'  →  '+dest for dest,ls in groups.items())
        lines='  '.join(sorted(serving))
        base=f'Tafel_{i}'
        args=['convert','-size','768x224','xc:white','-font','DejaVu-Sans-Bold',
              '-fill','#bd1631','-draw','rectangle 0,0 767,60','-fill','#16263a',
              '-draw','rectangle 0,158 767,223','-gravity','North']
        for y,label,colour,cap in [(1,lines,'white',48),(66,name,'#172334',63),(168,directions,'white',37)]:
            size=min(cap,int(1090/len(label)))
            args+=['-fill',colour,'-pointsize',str(size),'-annotate','+0+'+str(y+(cap-size)//2),label]
        run(args+['-type','TrueColor','BMP3:'+str(scenery/'texture'/(base+'.bmp'))],check=True)
        print('Steig',i,name,'|',directions)
        mesh='''xof 0303txt 0032
Mesh {
4;
-.81;1.754;-.09;,
.81;1.754;-.09;,
.81;2.227;-.09;,
-.81;2.227;-.09;;
4;
3;0,1,2;,3;0,2,3;,3;2,1,0;,3;3,2,0;;
MeshTextureCoords { 4; 0;1;, 1;1;, 1;0;, 0;0;; }
MeshMaterialList { 1;4;0,0,0,0;;
Material { 1;1;1;1;; 1; 0;0;0;; 0;0;0;; TextureFilename { "BOARD.bmp"; } }
}
}
'''
        write(scenery/'model'/(base+'.x'),mesh.replace('BOARD',base))
        write(scenery/f'Halt_{i}.sco',common+block('mesh',base+'.x'))
