import math,collections
def geometry(scenery,write,block,trees,obj,uid):
    def box(x,y,z,w,l,h,mat):
        ring=[(x+u*w/2,y+v*l/2) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        for i,a in enumerate(ring):
            b=ring[i-1]
            yield ([(*a,z),(*b,z),(*b,z+h),(*a,z+h)],mat)
        yield ([(*p,z+h) for p in ring],mat)
    def model(name,faces,colors):
        verts=[];indices=[];materials=[]
        for pts,mat in faces:
            a=len(verts)
            verts.extend(f'{x:.3f};{z:.3f};{y:.3f};' for x,y,z in pts)
            for k in range(2,len(pts)):
                for b,c in [(a+k-1,a+k),(a+k,a+k-1)]:
                    indices.append(f'3;{a},{b},{c};')
                    materials.append(str(mat))
        def seq(v):return str(len(v))+';\n'+',\n'.join(v)+';\n'
        s='xof 0303txt 0032\nMesh {\n'+seq(verts)+seq(indices)+'MeshMaterialList {\n'+str(len(colors))+';\n'+seq(materials)
        for col in colors:s+='Material { '+col+';1.0;; 1.0; 0;0;0;; 0;0;0;; }\n'
        write(scenery/'model'/(name+'.x'),s+'}\n}\n')
        return block('mesh',name+'.x')
    pole=list(box(0,0,0,.11,.11,2.4,0))+list(box(0,0,2.35,.43,.29,1.12,1))
    lamp='[trafficlight]\n\n'+model('Mast',pole,['.39;.41;.38','.05;.06;.06'])
    for i,(channel,c) in enumerate([('red','1;.03;.01'),('yellow','1;.72;0'),('green','.02;1;.32')]):
        circle=[(.14*math.cos(j*math.pi/6),-.16,3.26-i*.35+.14*math.sin(j*math.pi/6)) for j in range(12)]
        lamp+=model(channel,[(circle,0)],[c])+block('visible',channel,1)
    write(scenery/'Ampel.sco',lamp)
    marker=list(box(0,0,0,.065,.065,2.9,0))+list(box(0,0,2.3,.57,.07,.63,1))
    for x in [-.12,.12]:marker+=list(box(x,-.05,2.43,.055,.04,.35,2))
    marker+=list(box(0,-.05,2.58,.26,.04,.055,2))+list(box(0,0,1.1,.38,.07,.65,1))
    marker+=list(box(0,0,2.22,.58,.08,.08,2))
    write(scenery/'Halt.sco','[busstop]\n\n'+block('passengercabin','Warten.cfg')+model('Haltestelle',marker,['.3;.32;.36','1;1;.98','.82;.06;.08']))
    write(scenery/'Warten.cfg',''.join(block('passpos',x,y,.11,0,270) for x in [-.32,.42] for y in [-5,-4,-3,-2,-1,1,2,3]))
    for h in [4,8,12,16]:
        faces=list(box(0,0,0,.26,.26,h*.55,0))
        for i in range(8):
            def pt(j):return (.21*h*math.cos(j*math.pi/4),.21*h*math.sin(j*math.pi/4),h*.67)
            for z in [h*.38,h]:faces.append(([pt(i),pt(i+1),(0,0,z)],1+i%2))
        write(scenery/f'Baum{h}.sco',model(f'Baum{h}',faces,['.29;.23;.17','.21;.4;.17','.28;.46;.19']))
    for x,y,h in trees:obj(x,y,f'Wien_Sued\\Baum{max(4,h)}.sco',uid())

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
        lines='  '.join(sorted({p['line'] for p in d['patterns'] if sid in p['ids']}))
        base=f'Tafel_{i}'
        run(['convert','-size','512x128','xc:white','-font','DejaVu-Sans-Bold','-fill','#b40d28',
             '-draw','rectangle 0,0 511,56','-fill','white','-gravity','North','-pointsize','42',
             '-annotate','+0+2',lines,'-fill','#151a23','-pointsize',str(min(40,755//len(name))),
             '-annotate','+0+67',name,'-type','TrueColor','BMP3:'+str(scenery/'texture'/(base+'.bmp'))],check=True)
        mesh='''xof 0303txt 0032
Mesh {
4;
-.81;1.79;-.09;,
.81;1.79;-.09;,
.81;2.195;-.09;,
-.81;2.195;-.09;;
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
