'use strict';
const $=id=>document.getElementById(id), T=THREE;
let frameId, p, trip, road, renderer, scene, camera, pos, v, elapsed, next, openDoor, last, driving=false;
const pad=n=>String(n).padStart(2,'0'), clock=m=>pad(Math.floor(m/60))+':'+pad(Math.floor(m%60));
const nameOf=i=>D.stops[p.ids[i]][0], key={};
$('date').textContent=D.date.slice(6)+'.'+D.date.slice(4,6)+'.'+D.date.slice(0,4);
function option(el,value,label){$(el).add(new Option(label,value))}
for(const line of ['68A','68B','15A']){
 const b=document.createElement('button');b.textContent=line;$('lines').append(b);
 b.onclick=()=>{
  for(const a of $('lines').children)a.classList.toggle('active',a===b);
  $('route').length=0;
  D.patterns.forEach((q,i)=>{if(q.line===line)option('route',i,D.stops[q.ids[0]][0]+' → '+D.stops[q.ids.at(-1)][0]+' · '+q.runs.length+'× ('+clock(q.runs[0][0])+')')});
  $('route').onchange();
 }
}
$('route').onchange=()=>{
 p=D.patterns[+$('route').value];road=D.shapes[p.shape];$('run').length=0;
 p.runs.forEach(([start,j],i)=>option('run',i,clock(start)+' – '+clock(start+p.profiles[j].at(-1))));
 $('run').onchange();drawMap();
};
$('run').onchange=()=>{
 trip=p.runs[+$('run').value];
 $('stats').textContent=p.ids.length+' Haltestellen · '+(p.dist.at(-1)/1000).toFixed(2).replace('.',',')+' km · '+Math.round(p.profiles[trip[1]].at(-1))+' min';
};
function drawMap(){
 const c=$('map'),w=c.width=innerWidth,h=c.height=innerHeight,g=c.getContext('2d');
 const xs=road.map(a=>a[0]),ys=road.map(a=>a[1]),mid=a=>(Math.min(...a)+Math.max(...a))/2;
 const l=$('panel').getBoundingClientRect().right;
 const s=Math.min((w-l)*.81/(Math.max(...xs)-Math.min(...xs)),h*.74/(Math.max(...ys)-Math.min(...ys)));
 const point=([x,y])=>[(w+l)/2+(x-mid(xs))*s,h/2-(y-mid(ys))*s];
 g.fillStyle='#132e38';g.fillRect(0,0,w,h);
 for(const [,ring] of D.houses){g.fillStyle='#22444d';g.beginPath();for(const a of ring)g.lineTo(...point(a));g.fill()}
 for(const r of [...Object.values(D.shapes),road]){
  g.strokeStyle=r===road?'#ffcf56':'#44616d';g.lineWidth=r===road?5:3;g.lineJoin='round';g.beginPath();for(const a of r)g.lineTo(...point(a));g.stroke()
 }
 p.ids.forEach((id,i)=>{let [x,y]=point(D.stops[id].slice(1));g.beginPath();g.arc(x,y,5,0,7);g.fillStyle='white';g.fill();g.strokeStyle='#152737';g.lineWidth=2;g.stroke();
 if(!i||i===p.ids.length-1){g.font='bold 17px sans-serif';let str=nameOf(i),width=g.measureText(str).width;
 g.lineWidth=5;g.strokeStyle='#132e38';let tx=Math.min(w-width-12,Math.max(l+12,x-width/2)),ty=y+(y<h/2?-17:27);g.strokeText(str,tx,ty);g.fillText(str,tx,ty)}
 })
}
onresize=()=>{drawMap();if(renderer){renderer.setSize(innerWidth,innerHeight);camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix()}};
$('lines').firstChild.click();
function init(){
 renderer=new T.WebGLRenderer({canvas:$('screen'),antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));
 camera=new T.PerspectiveCamera(67,innerWidth/innerHeight,.1,550);
 scene=new T.Scene();scene.background=new T.Color(0xb9dbef);scene.fog=new T.Fog(0xc4dce4,60,330);
 onresize();
 const ground=new T.Mesh(new T.PlaneGeometry(12000,12000),new T.MeshBasicMaterial({color:0x829966}));ground.rotation.x=-Math.PI/2;ground.position.set(3500,0,-2000);scene.add(ground);
 let verts=[],colors=[],uv=[];
 function tri(a,b,c,color,tex=[0,0,0,0,0,0]){
  verts.push(...a,...b,...c);let col=new T.Color(color);for(let i=0;i<3;i++)colors.push(col.r,col.g,col.b);uv.push(...tex)
 }
 function flush(map=null){
  const geom=new T.BufferGeometry();
  for(let [k,arr,size] of [['position',verts,3],['color',colors,3],['uv',uv,2]])geom.setAttribute(k,new T.Float32BufferAttribute(arr,size));
  scene.add(new T.Mesh(geom,new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide,map})));verts=[];colors=[];uv=[];
 }
 for(let [arr,y,c] of [[D.road,.04,0x535960],[D.walk,.11,0xb7b5af]])for(let t of arr)tri(...t.map(([x,z])=>[x,y,-z]),c);
 for(let [n,x,z] of Object.values(D.stops)){
  for(let j=0;j<2;j++){let a=j?.03:.34,b=j?0:2.55,h=j?2.55:3.15;
   for(let dx of [0,1]){let pt=(k,y)=>[x+k*dx,y,-z+k*(1-dx)],color=j?0x343d45:0xffcc25;
   tri(pt(-a,b),pt(a,b),pt(a,h),color);tri(pt(-a,b),pt(-a,h),pt(a,h),color)}
  }
 }
 flush();
 const tile=document.createElement('canvas');tile.width=tile.height=128;
 let g=tile.getContext('2d');g.fillStyle='#eee9e1';g.fillRect(0,0,128,128);g.fillStyle='#b8b2a1';g.fillRect(0,120,128,8);
 g.fillStyle='white';g.fillRect(28,20,72,80);g.fillStyle='#516575';g.fillRect(32,24,64,72);g.fillStyle='#91a5b1';g.fillRect(32,24,64,18);g.fillStyle='#d5dad9';g.fillRect(61,24,4,72);
 let texture=new T.CanvasTexture(tile);texture.colorSpace=T.SRGBColorSpace;texture.wrapS=texture.wrapT=T.RepeatWrapping;
 for(const [h,ring] of D.houses){
  ring.forEach(([x,z],i)=>{
   const [u,w]=ring[(i+1)%ring.length],a=[x,0,-z],b=[u,0,-w],c=[u,h,-w],d=[x,h,-z];
   let m=Math.max(1,Math.round(Math.hypot(u-x,w-z)/3.3)),n=Math.round(h/3.2);
   let col=Math.abs(u-x)>Math.abs(w-z)?0xffebd0:0xc2c5c6;
   tri(a,b,c,col,[0,0,m,0,m,n]);tri(a,c,d,col,[0,0,m,n,0,n])
  })
 }
 flush(texture)
 // Place the guidance markings on the active path only.
 const marks=new T.Group();scene.add(marks);scene.userData.marks=marks;
 const trunk=new T.InstancedMesh(new T.CylinderGeometry(.13,.21,4,6),new T.MeshBasicMaterial({color:0x54483a}),2000);
 const crowns=new T.InstancedMesh(new T.IcosahedronGeometry(1,1),new T.MeshBasicMaterial(),2000);
 const m=new T.Matrix4();let count=0;
 for(const [tx,tz] of D.trees.slice(0,2000)){
    trunk.setMatrixAt(count,m.makeTranslation(tx,2,-tz));
    crowns.setMatrixAt(count,m.makeScale(2.4,3.3,2.4).setPosition(tx,5.3,-tz));
    crowns.setColorAt(count,new T.Color([0x426b44,0x537a39,0x658449,0x648047][count%4]));count++;
 }
 trunk.count=crowns.count=count;scene.add(trunk,crowns);

}
function guidance(){
 const group=scene.userData.marks;
 for(const mesh of group.children){mesh.geometry.dispose();mesh.material.dispose()}
 group.clear();
 const v=[];
 function strip(m,length,offset,width,y){
  let [x,z]=at(m),[u,w]=at(m+length),l=Math.hypot(u-x,w-z)||1;
  let pt=(a,b,k)=>[a+(w-z)*k/l,y,-b+(u-x)*k/l];
  let a=pt(x,z,offset),b=pt(u,w,offset),c=pt(u,w,offset+width),d=pt(x,z,offset+width);
  v.push(...a,...b,...c,...a,...c,...d)
 }
 for(let m=0;m<p.dist.at(-1);m+=8)strip(m,3,-1.7,.14,.065);
 for(let m of p.dist){
  strip(m-10,20,3.1,.18,.07);
  for(let j=-10;j<=10;j+=4)strip(m+j,.2,2.2,.9,.07)
 }
 const geom=new T.BufferGeometry();geom.setAttribute('position',new T.Float32BufferAttribute(v,3));
 group.add(new T.Mesh(geom,new T.MeshBasicMaterial({color:0xfaf5e3,side:T.DoubleSide})))
}
function at(m){
 let i=1;while(i<road.length-1&&road[i][2]<m)i++;
 let a=road[i-1],b=road[i],f=(m-a[2])/(b[2]-a[2]||1);
 return [a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f]
}
function resetKeys(){key.gas=key.brake=false}
for(let id of ['gas','brake']){
 $(id).onpointerdown=e=>{$(id).setPointerCapture(e.pointerId);key[id]=true};
 $(id).onlostpointercapture=$(id).onpointercancel=$(id).onpointerup=()=>key[id]=false
}
onblur=resetKeys;
$('go').onclick=()=>{
 if(!renderer)init();guidance();
 $('home').hidden=true;$('drive').hidden=false;resetKeys();pos=v=elapsed=next=0;openDoor=false;driving=true;last=performance.now();frameId=requestAnimationFrame(frame)
};
$('back').onclick=()=>{driving=false;cancelAnimationFrame(frameId);$('home').hidden=false;$('drive').hidden=true;resetKeys();drawMap()};
$('door').onclick=()=>{
 if(v>.12||next>=p.ids.length||Math.abs(pos-p.dist[next])>12)return;
 v=0;openDoor=!openDoor;if(!openDoor)next++;
};
function frame(t){
 if(!driving)return;
 const dt=Math.max(0,Math.min(.08,(t-last)/1000));last=t;
 if(document.hidden){resetKeys();frameId=requestAnimationFrame(frame);return}
 elapsed+=dt;
 v=openDoor||next===p.ids.length?0:Math.min(15,Math.max(0,v+dt*(key.brake?-3.7:key.gas?1.55:-.32)));
 pos=Math.min(p.dist.at(-1),pos+v*dt);
 let [x,z]=at(pos),[u,w]=at(pos+8);
 camera.position.set(x,2.38,-z);camera.lookAt(u,1.36,-w);renderer.render(scene,camera);
 const end=next===p.ids.length,dist=p.dist[next]-pos;
 $('speed').textContent=Math.round(v*3.6)+' km/h';
 $('info').innerHTML=end?p.line+' · Fahrt beendet':p.line+'　'+nameOf(next)+'<small>'+Math.round(Math.max(0,dist))+' m　·　Soll '+clock(trip[0]+p.profiles[trip[1]][next])+'　·　Ist '+clock(trip[0]+elapsed/60)+'</small>';
 $('door').textContent=openDoor?'Schließen':'Öffnen';
 $('hint').textContent=end?'Endstation':openDoor?'Türen offen':dist< -12?'Halt verpasst':dist<=12&&v<=.12?'Türen öffnen':dist<v*v/7.4+8?'Bremsen':'';
 if(dist< -12){next++}
 if(pos>=p.dist.at(-1))v=0;
 frameId=requestAnimationFrame(frame)
}
