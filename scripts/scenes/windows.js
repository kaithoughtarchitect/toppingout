/* Four windows in the site fence ("Why Topping Out") and what you see through them: a night's work, an inspection, a builder
   whose model is swapped, and the site diary. Each is a small scene of its own, built from kit.js. One renderer draws them all,
   and each picture is copied into its window. As in the film, what you see follows from the time alone. */
(function(){
"use strict";
var fence=document.getElementById("hoard"),T=window.THREE,PI=Math.PI,TAU=PI*2,ink=0x101316,amber=0xFBB401;
if(!fence||!T||!window.IntersectionObserver)return;
var WORDS=__WINDOWS__;

/* ---------- what all four have ---------- */
function world(o){
 var S=new T.Scene(),fill=new T.HemisphereLight(o.sky,o.ground,o.fill),key=new T.DirectionalLight(o.sun,o.key);
 key.position.set(-6,11,7);key.castShadow=true;key.shadow.mapSize.set(1024,1024);key.shadow.bias=-0.0008;key.shadow.normalBias=0.02;
 (function(c){c.left=-6.5;c.right=6.5;c.top=5.5;c.bottom=-5.5;c.near=1;c.far=34})(key.shadow.camera);
 /* The same set of lights as the film's, used or not: the graphics card then has most of its work done before a window opens. */
 var spare=new T.DirectionalLight(0xffffff,0),lamp=new T.PointLight(0xffb45a,0,5),lamp2=new T.PointLight(0xffb45a,0,5);S.add(fill,key,spare,lamp,lamp2);
 return {S:S,K:siteKit(T,S),lamp:lamp,C:new T.OrthographicCamera(-1,1,1,-1,0.1,90),view:{x:0,y:0,z:0,w:8,psi:0.4,tilt:0.42},fill:fill,key:key}
}
function ground(w,wide,deep,top,edge,under,draw){
 var c=document.createElement("canvas"),x=c.getContext("2d"),k=72;c.width=wide*k;c.height=deep*k;x.scale(k,k);x.translate(wide/2,deep/2);
 x.fillStyle=top;x.fillRect(-wide/2,-deep/2,wide,deep);
 for(var i=0;i<300;i++){x.fillStyle=i%2?"rgba(10,16,24,.045)":"rgba(255,255,255,.06)";x.fillRect((rnd(i)-0.5)*wide,(rnd(i+0.5)-0.5)*deep,0.1+rnd(i+0.2)*0.7,0.03+rnd(i+0.7)*0.08)}
 draw(x);
 var m=new T.Mesh(w.K.plane,new T.MeshLambertMaterial({map:new T.CanvasTexture(c)}));m.material.map.anisotropy=8;m.rotation.x=-PI/2;m.scale.set(wide,deep,1);m.receiveShadow=true;w.S.add(m);
 w.K.batch().box(edge,0,-0.09,0,wide,0.16,deep).box(under,0,-0.4,0,wide-0.12,0.5,deep-0.12).finish().castShadow=false
}
function tape(x,x0,z,len){                                         /* the edge of the site */
 for(var i=0;i<len/0.5;i++){x.fillStyle=i%2?"#fbb401":"#15191c";x.beginPath();x.moveTo(x0+i*0.5,z);x.lineTo(x0+i*0.5+0.5,z);x.lineTo(x0+i*0.5+0.75,z-0.24);x.lineTo(x0+i*0.5+0.25,z-0.24);x.fill()}
}
/* a small drawn sign that always faces you, h high */
function sprite(w,cw,ch,h,draw){
 var c=document.createElement("canvas");c.width=cw;c.height=ch;draw(c.getContext("2d"));
 var m=new T.SpriteMaterial({map:new T.CanvasTexture(c),transparent:true,depthTest:false,depthWrite:false}),p=new T.Sprite(m);p.center.set(0.5,0);p.visible=false;w.S.add(p);
 return function(x,y,z,s,o,turned){p.visible=s>0.01&&o!==0;if(!p.visible)return;p.position.set(x,y,z);p.scale.set(h*cw/ch*s,h*s,1);m.opacity=o===undefined?1:o;m.rotation=turned||0}
}
function badge(w,color,mark){
 return sprite(w,132,156,0.66,function(x){
  x.fillStyle="#101316";x.beginPath();x.moveTo(4,4);x.lineTo(128,4);x.lineTo(128,128);x.lineTo(84,128);x.lineTo(66,154);x.lineTo(48,128);x.lineTo(4,128);x.closePath();x.fill();
  x.fillStyle=color;x.fillRect(14,14,104,104);x.fillStyle=x.strokeStyle="#101316";
  if(mark==="ok"){x.lineWidth=17;x.beginPath();x.moveTo(35,68);x.lineTo(58,90);x.lineTo(98,42);x.stroke()}
  else{x.fillRect(57,30,18,46);x.fillRect(57,86,18,17)}
 })
}
function dust(w,color){                                            /* what a landing raises; u from 0 to 1 */
 var m=new T.SpriteMaterial({map:w.K.soft,color:color,transparent:true,depthWrite:false}),list=[];
 for(var i=0;i<9;i++){var p=new T.Sprite(m);p.visible=false;w.S.add(p);list.push(p)}
 return function(x,y,z,u,size){
  m.opacity=0.6*(1-u);
  list.forEach(function(p,i){
   p.visible=u>0&&u<1;if(!p.visible)return;
   var a=i/9*TAU+rnd(i)*0.6,r=size*(0.35+0.9*(1-Math.pow(1-u,3)));p.position.set(x+Math.cos(a)*r,y+0.06+0.25*u*rnd(i+3),z+Math.sin(a)*r);p.scale.setScalar(size*(0.4+0.5*u))
  })
 }
}
function wave(w,color){                                            /* a ring that runs out over the ground */
 var m=new T.Mesh(new T.RingGeometry(0.86,1,48),new T.MeshBasicMaterial({color:color,transparent:true,depthWrite:false,side:T.DoubleSide}));m.rotation.x=-PI/2;w.S.add(m);
 return function(x,y,z,u,size){m.visible=u>0&&u<1;m.position.set(x,y,z);m.scale.setScalar(Math.max(0.01,size*(0.2+0.8*(1-Math.pow(1-u,2.5)))));m.material.opacity=0.95*(1-u)}
}
function between(u){return Math.sin(PI*clamp(u))}
function turn(a,b,u){var d=((b-a+PI)%TAU+TAU)%TAU-PI;return a+d*u}
function walk(p,t,on){
 var s=Math.sin(t*13)*0.78*on;p.legs[0].rotation.x=s;p.legs[1].rotation.x=-s;p.arms[0].rotation.x=-0.8*s;p.arms[1].rotation.x=0.8*s;p.body.position.y=0.38+0.04*Math.abs(Math.cos(t*13))*on
}
function arms(p,a,b){p.arms[0].rotation.x=a;p.arms[1].rotation.x=b===undefined?a:b}
/* somebody walks from point to point: [time, x, z, the way to face while standing there] each */
function stroll(p,t,way){
 var i=0,head=function(k){var a=way[k],b=way[k+1]||a,dx=b[1]-a[1],dz=b[2]-a[2];return Math.abs(dx)+Math.abs(dz)>0.01?Math.atan2(dx,dz):a[3]||0};
 while(i<way.length-1&&t>=way[i+1][0])i++;
 var a=way[i],b=way[i+1]||a,u=b===a?0:clamp((t-a[0])/(b[0]-a[0])),moves=u>0&&u<1&&Math.abs(b[1]-a[1])+Math.abs(b[2]-a[2])>0.01;
 p.position.x=lerp(a[1],b[1],u);p.position.z=lerp(a[2],b[2],u);p.rotation.y=i?turn(head(i-1),head(i),ramp(t,a[0],0.16)):head(0);
 walk(p,t,moves?1:0);return moves
}
/* the camera's way: [time, x, y, z, how much fits across, from which side, how steeply] each */
function ride(v,t,way){
 var i=0;while(i<way.length-1&&t>=way[i+1][0])i++;
 var a=way[i],b=way[i+1]||a,u=a===b?1:ease((t-a[0])/(b[0]-a[0]));
 v.x=lerp(a[1],b[1],u);v.y=lerp(a[2],b[2],u);v.z=lerp(a[3],b[3],u);v.w=lerp(a[4],b[4],u);v.psi=lerp(a[5],b[5],u);v.tilt=lerp(a[6],b[6],u)
}
var here={x:0,y:0,z:0,swing:0};

/* ---------- 1. One goal, every job: you press go and sleep, and the crane adds a room for every job until morning ---------- */
function night(words){
 var w=world({sky:0xa9c1ff,ground:0x26365c,fill:0.6,sun:0x9db8ff,key:0.5}),S=w.S,K=w.K,i;
 var GO=0.72,JOBS=6,FIRST=1.95,EACH=0.97,DAWN=7.75,UP=8.75,BED={x:-2.95,z:0.1},BTN={x:-1.75,z:1.85},SITE={x:2.05,z:-0.55},FROM={x:7.0,y:0.25,z:1.0};
 w.len=11.4;w.best=5.42;
 ground(w,12.4,5.6,"#3a4f78","#6d87ba","#1a2846",function(x){
  x.fillStyle="#9a4f43";x.fillRect(-4.65,-1.05,3.45,2.2);x.strokeStyle="#eab072";x.lineWidth=0.07;x.strokeRect(-4.5,-0.9,3.15,1.9);
  x.strokeStyle="#f2b21c";x.lineWidth=0.08;x.setLineDash([0.34,0.22]);x.strokeRect(SITE.x-2.45,SITE.z-1.4,4.9,2.8);x.setLineDash([]);tape(x,-6.2,2.8,12.4)
 });
 var wood=0x8a5c3b;
 K.batch().box(wood,BED.x,0.2,BED.z,2.24,0.16,1.24).box(0xf2f4ef,BED.x,0.37,BED.z,2.1,0.2,1.12).box(wood,BED.x+1.12,0.52,BED.z,0.1,1.04,1.28).box(wood,BED.x-1.12,0.31,BED.z,0.1,0.56,1.28).box(0xffffff,BED.x+0.76,0.53,BED.z,0.44,0.14,0.78)
  .drum(ink,BED.x-1.35,0.04,BED.z-1.0,0.2,0.08).box(ink,BED.x-1.35,0.8,BED.z-1.0,0.05,1.5,0.05)
  .box(0x26323f,BTN.x,0.25,BTN.z,0.96,0.5,0.84).box(ink,BTN.x,0.04,BTN.z,1.06,0.08,0.94)
  .box(0x39485a,SITE.x,0.08,SITE.z,4.6,0.16,2.3).box(0xe3e9ec,SITE.x,0.19,SITE.z,4.4,0.08,2.1).finish();
 var name=K.sign("go",0.78,0.4,"#FBB401","#101316",{k:220,size:0.98,y:0.44});name.position.set(BTN.x,0.27,BTN.z+0.425);S.add(name);
 var cap=K.solid(amber,K.round);cap.scale.set(0.62,0.22,0.62);
 var shade=K.solid(0xffe2a6,K.cone);shade.scale.set(0.62,0.5,0.62);shade.position.set(BED.x-1.35,1.68,BED.z-1.0);
 var lamp=w.lamp;lamp.position.set(BED.x-0.6,1.9,BED.z+0.5);
 var cover=K.group(BED.x-1.04,0.49,BED.z);K.batch(cover).box(0xf0702c,0.68,0.06,0,1.36,0.46,1.2).box(0xfff6e6,1.3,0.07,0,0.2,0.46,1.21).finish();
 var flip=K.group(0,0,0),you=K.person(0xf6f6f0,0x3f86dc,flip),ring=wave(w,0xffcf45);flip.scale.setScalar(1.12);
 var zs=[0,1,2].map(function(){return sprite(w,72,72,0.62,function(x){x.fillStyle="#fff";x.font='800 78px "Big Shoulders Display","Arial Narrow",Impact,sans-serif';x.textAlign="center";x.textBaseline="middle";x.fillText("Z",36,41)})});
 var slots=[],rooms=[],holes=[];
 for(i=0;i<JOBS;i++){
  var s={x:SITE.x+(i%3-1)*1.34,y:0.24+Math.floor(i/3)*0.89,z:SITE.z},q=K.group(s.x,s.y,s.z);slots.push(s);holes.push(K.wires(q,0x8fdcff,1.25,0.86,1.7));rooms.push(K.room("0"+(i+1)))
 }
 var crane=K.crane(5.2,-1.6,4.25,6.6),fly=K.flag(null,SITE.x+0.25,0.24+1.78,SITE.z),c1=new T.Color(),c2=new T.Color();
 var DAY=[0x4f93bd,0xbfe0ea],DUSK=[0x4a4585,0xf5a06c],NIGHT=[0x070f26,0x22437c];
 /* the sky: a sheet behind everything, held by the camera, with the stars, the moon and the sun on it */
 var up=new T.Group(),sheet=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({vertexColors:true,depthWrite:false,depthTest:false})),paint=new T.Float32BufferAttribute(new Float32Array(12),3);
 w.C.add(up);S.add(w.C);up.position.z=-86;up.add(sheet);sheet.renderOrder=-9;sheet.geometry.setAttribute("color",paint);
 function disc(order,c,add,draw){
  var m=new T.SpriteMaterial({color:c,transparent:true,depthWrite:false,blending:add?T.AdditiveBlending:T.NormalBlending}),p=new T.Sprite(m);
  if(draw){var cv=document.createElement("canvas");cv.width=cv.height=128;draw(cv.getContext("2d"));m.map=new T.CanvasTexture(cv)}else m.map=K.soft;
  p.renderOrder=order;up.add(p);return function(x,y,s,o){p.visible=o>0.01;m.opacity=o;p.position.set(x,y,0);p.scale.set(s,s,1)}
 }
 var stars=[0,1,2].map(function(k){
  var m=K.clear(0xfff6e3,0),b=K.batch(up,m);for(var i=0;i<17;i++){var z=0.0032+0.0034*rnd(i+k*17+0.77);b.box(0xffffff,rnd(i+k*17)-0.5,0.5-rnd(i+k*17+0.31)*0.72,0,z,z*1.85,0.001)}
  var q=b.finish(true);q.renderOrder=-8;return q
 });
 var glow=disc(-7,0xffeeb8,true),moon=disc(-6,0xfff3cf,false,function(x){x.fillStyle="#fff";x.beginPath();x.arc(64,64,60,0.9,0.9+PI,false);x.arc(64+25,64-20,56,0.9+PI-0.24,0.9+0.24,true);x.fill()}),
  shine=disc(-5,0xffdc9c,true),sun=disc(-4,0xfff0c2,false,function(x){x.fillStyle="#fff";x.beginPath();x.arc(64,64,62,0,TAU);x.fill()});
 w.sky=function(v,tall,t){
  var d=ramp(t,DAWN-0.2,1.7),warm=between(d),W=v.w,H=v.w*tall,u=clamp((t-0.9)/(DAWN-0.6)),x=(lerp(0.07,0.7,u)-0.5)*W,y=(0.36*between(u))*H,i;
  for(i=0;i<4;i++){var k=i<2?0:1;c1.setHex(DAY[k]).lerp(c2.setHex(NIGHT[k]),1-d).lerp(c2.setHex(DUSK[k]),0.85*warm);paint.setXYZ(i,c1.r,c1.g,c1.b)}
  paint.needsUpdate=true;sheet.scale.set(W,H,1);
  stars.forEach(function(q,j){q.scale.set(W,H,1);q.visible=d<0.99;q.material.opacity=(1-d)*(0.6+0.35*Math.sin(t*2.3+j*2.1))});
  glow(x,y,0.62*H,(1-d)*0.34);moon(x,y,0.155*H,1-d);
  y=lerp(-0.36,0.14,d)*H;shine(-0.3*W,y,1.1*H,0.62*d);sun(-0.3*W,y,0.25*H,d)
 };
 w.shot=[[0,-2.25,0.75,1.5,4.7,0.42,0.36],[0.95,-2.25,0.75,1.5,4.9,0.42,0.36],[2.1,0.15,1.25,0.35,10.6,0.46,0.38],[8.3,0.3,1.25,0.35,10.3,0.46,0.38],[9.5,0.45,1.5,0.3,9.9,0.4,0.37],[11.4,0.5,1.5,0.3,9.6,0.36,0.37]];
 function now(t){return t<FIRST?lerp(22.6,23.1,t/FIRST):t<DAWN?lerp(23.1,30.2,(t-FIRST)/(DAWN-FIRST)):lerp(30.2,31.1,clamp((t-DAWN)/1.6))}
 w.at=function(t){
  var d=ramp(t,DAWN-0.2,1.7),n=1-d,warm=between(d)*0.9,u,k,into=ease((t-1.02)/0.56),out=ease((t-UP)/0.55);
  /* you: up with both arms, down on the button, into bed; in the morning out again */
  var a=out>0?[BED.x-0.42,0.6,BED.z]:[BTN.x-0.92,0,BTN.z+0.1],b=out>0?[0.25,0,2.05]:[BED.x-0.42,0.6,BED.z],m=out>0?out:into,hop=0.5*between((t-0.34)/0.4),joy=ramp(t,UP+0.62,0.14);
  flip.position.set(lerp(a[0],b[0],m),lerp(a[1],b[1],m)+(out>0?1.5:1.05)*between(m)+hop+0.3*joy*Math.abs(Math.sin((t-UP-0.62)*6.4))*(1-ramp(t,10.6,0.3)),lerp(a[2],b[2],m));
  flip.rotation.z=-PI/2*(into-out);you.rotation.y=out>0?turn(-PI/2,-0.12,out):turn(1.0,-PI/2,into);
  k=ramp(t,0.24,0.24)*(1-ramp(t,GO-0.07,0.08));u=ramp(t,GO-0.07,0.08)*(1-ramp(t,0.98,0.12));
  arms(you,-2.75*k-1.15*u-2.8*joy+0.25*joy*Math.sin(t*13));you.legs[0].rotation.x=you.legs[1].rotation.x=0.5*hop;
  var press=t<GO-0.02?0:Math.exp(-(t-GO+0.02)*3.2);cap.position.set(BTN.x,0.6-0.13*press,BTN.z);cap.material.emissive.setHex(0xff9d00).multiplyScalar(0.12+(t<GO?0.12*Math.sin(t*9)+0.1:0.25+0.6*press));ring(BTN.x,0.03,BTN.z,(t-GO)/0.7,3.4);
  cover.scale.x=Math.max(0.02,ramp(t,1.5,0.3)*(1-ramp(t,UP-0.2,0.25)));cover.scale.y=1+0.07*Math.sin(t*3.1)*(into-out);
  zs.forEach(function(z,j){var p=((t*0.52+j/3)%1+1)%1,on=ramp(t,1.95,0.4)*(1-ramp(t,DAWN+0.35,0.4));z(BED.x+0.7+0.3*p+0.14*Math.sin(p*7+j),1.05+1.7*p,BED.z+0.1,on*(0.5+0.8*p),Math.min(1,between(p)*2.2),0.25*Math.sin(p*5))});
  /* the crane, once for every job */
  var busy=false;
  for(i=0;i<JOBS;i++){
   var t0=FIRST+i*EACH,s=slots[i],r=rooms[i];u=(t-t0)/0.6;
   holes[i].visible=t>GO+0.12+i*0.07&&u<1;holes[i].material.opacity=0.62*(1-ramp(u,0.8,0.2));r.visible=u>0;r.rotation.z=0;
   if(u>0&&u<1){carry(FROM,s,0,s.y+1.05,u,here);r.position.set(here.x+here.swing,here.y,here.z);r.rotation.z=-here.swing*0.5;K.look(r,0,1,false);crane.hook(here.x,here.y+0.86,here.z,here.swing);busy=true}
   else if(u>=1){r.position.set(s.x,s.y+0.06*Math.exp(-9*(u-1))*Math.cos((u-1)*14),s.z);K.look(r,0,1,true)}
  }
  if(!busy){
   k=Math.floor((t-FIRST)/EACH);
   if(t<FIRST)crane.hook(FROM.x,FROM.y+2.6-1.74*ramp(t,FIRST-0.5,0.5),FROM.z,0);
   else if(k<JOBS-1){s=slots[k];carry({x:s.x,y:s.y+0.86,z:s.z},{x:FROM.x,y:FROM.y+0.86,z:FROM.z},0,s.y+1.9,(t-FIRST-k*EACH-0.6)/(EACH-0.6),here);crane.hook(here.x,here.y,here.z,here.swing)}
   else{s=slots[JOBS-1];carry({x:s.x,y:s.y+0.86,z:s.z},{x:4.5,y:3.0,z:1.3},0,3.2,(t-FIRST-(JOBS-1)*EACH-0.6)/1.3,here);crane.hook(here.x,here.y,here.z,here.swing)}
  }
  fly(t,t-(DAWN+0.55));
  /* night, dawn, day */
  w.fill.color.copy(c1.setHex(0xd4e9ff)).lerp(c2.setHex(0x7d9be6),n);w.fill.groundColor.setHex(0x6d7280).lerp(c2.setHex(0x2a3c66),n);w.fill.intensity=0.74-0.1*n;
  w.key.color.copy(c1.setHex(0xfff3dd)).lerp(c2.setHex(0xffa563),warm).lerp(c2.setHex(0x9ab8ff),n*0.85);w.key.intensity=0.76-0.28*n;w.key.position.set(-6-2*warm,11-4*warm,7);
  crane.paint.emissive.setHex(0xf88700).multiplyScalar(0.02+0.26*n);crane.cab.color.setHex(0x7ba6c0).lerp(c2.setHex(0xffeb9c),n);crane.rope.color.setHex(0x1b2a42).lerp(c2.setHex(0xc3d2ea),n);crane.red.opacity=n*Math.pow(Math.max(0,Math.cos(t*4.4)),6);
  K.lit.color.setHex(0xffe9b8).lerp(c2.setHex(0xffd27d),n);K.plates.forEach(function(p){p.emissiveIntensity=0.06+0.42*n});
  k=1-ramp(t,1.75,0.3);lamp.intensity=1.25*k;shade.material.emissive.setHex(0xffb347).multiplyScalar(0.75*k)
 };
 w.fade=function(t){return Math.max(1-ramp(t,0,0.25),ramp(t,w.len-0.35,0.35))};
 w.say=function(t){
  var h=now(t),m=Math.floor((h%1)*6),done=clamp(Math.floor((t-FIRST-0.6)/EACH)+1,0),k=0;for(i=0;i<JOBS;i++)if(t>=FIRST+i*EACH+0.6)k++;
  return ("0"+Math.floor(h)%24).slice(-2)+":"+m+"0"+(k?" \u00b7 "+k+" "+words[0]:done?"":"")
 };
 return w
}

/* ---------- 2. Checked by a rival: it finds the one bad piece, that is replaced, and Greptile and the tests look last ---------- */
function inspection(words){
 var w=world({sky:0xffffff,ground:0xf0c860,fill:0.82,sun:0xffffff,key:0.56}),S=w.S,K=w.K,Q=0.54,LOW=0.16,i,r,c;
 var GREEN=0.9,BLUE=2.15,FOUND=2.85,OUT=3.75,PUSH=4.75,LAST=5.65,PASS=6.95,LIFT=7.75;
 w.len=10.2;w.best=7.12;
 ground(w,10,5.4,"#f4ab00","#ffd35c","#a87000",function(x){
  x.fillStyle="#101316";x.beginPath();x.arc(0,0,1.5,0,TAU);x.fill();x.fillStyle="#3b2d08";x.beginPath();x.arc(0,0,1.38,0,TAU);x.fill();
  x.strokeStyle="rgba(16,19,22,.75)";x.lineWidth=0.07;x.setLineDash([0.34,0.22]);x.strokeRect(-3.0,-1.95,6.0,3.9);x.setLineDash([])
 });
 var lift=K.group(0,0,0),block=K.group(0,LOW,0,lift),skin=[],smooth=new T.CylinderGeometry(0.5,0.5,1,48);
 K.batch(lift).drum(0x26323f,0,0,0,1.3,0.16,smooth).drum(0xe9eeee,0,0.1,0,1.18,0.08,smooth).finish();
 for(r=0;r<3;r++){
  skin.push(K.paint.clone());var b=K.batch(block,skin[r]);b.box(0x221c10,0,(r+0.5)*Q-0.03,0,3*Q-0.09,Q-0.06,3*Q-0.09);
  for(c=0;c<9;c++)if(r!==1||c!==7)b.box(rnd(r*9+c)>0.5?0xfbfaf4:0xeceade,(c%3-1)*Q,(r+0.5)*Q,(Math.floor(c/3)-1)*Q,Q-0.036,Q-0.036,Q-0.036);
  b.finish()
 }
 var bad=K.solid(0xf4f3ea),good=K.solid(0xfbfaf4);bad.scale.setScalar(Q-0.036);good.scale.setScalar(Q-0.036);
 /* the skip for what fails, and the ledger */
 K.batch().box(0x26323f,2.75,0.08,1.55,1.15,0.1,0.85).box(0x26323f,2.75,0.34,1.98,1.15,0.6,0.07).box(0x26323f,2.75,0.34,1.12,1.15,0.6,0.07).box(0x26323f,2.2,0.34,1.55,0.07,0.6,0.85).box(0x26323f,3.3,0.34,1.55,0.07,0.6,0.85)
  .box(0xd8402b,2.75,0.58,2.02,1.17,0.1,0.02).box(0xd8402b,2.17,0.58,1.55,0.02,0.1,0.87).finish();
 var stand=K.group(3.45,0,-1.2);stand.rotation.y=-0.36;
 K.batch(stand).box(ink,0,1.32,-0.05,1.66,1.86,0.08).box(ink,-0.62,0.3,-0.1,0.08,0.7,0.08).box(ink,0.62,0.3,-0.1,0.08,0.7,0.08).box(0xd8402b,0,2.2,0,0.5,0.14,0.1).finish();
 var page=K.sign("",1.5,1.68,"#fffdf2","#101316",{k:150});page.position.set(0,1.3,0.005);stand.add(page);
 var pass=K.sign("PASS",1.3,0.58,null,"#1a7f49",{k:200,edge:"#1a7f49",size:0.8,y:0.55});pass.position.set(0,1.02,0.03);pass.renderOrder=2;page.renderOrder=1;stand.add(pass);
 var wrote="";
 function ledger(state){
  if(wrote===state)return;wrote=state;var x=page.ink,k=150,i;x.fillStyle="#fffdf2";x.fillRect(0,0,1.5*k,1.68*k);
  x.fillStyle="#101316";x.font='800 40px "Big Shoulders Display","Arial Narrow",Impact,sans-serif';x.textAlign="left";x.textBaseline="middle";x.fillText("LEDGER",20,30);x.fillRect(20,54,1.5*k-40,5);
  for(i=0;i<5;i++){
   var y=84+i*35,m=state[i];x.fillStyle="#c9c7ba";x.fillRect(64,y-5,[120,96,128,88,110][i],9);x.strokeStyle="#101316";x.lineWidth=4;x.strokeRect(22,y-13,26,26);
   if(m==="v"){x.strokeStyle="#1a7f49";x.lineWidth=8;x.beginPath();x.moveTo(24,y);x.lineTo(34,y+10);x.lineTo(54,y-17);x.stroke()}
   if(m==="x"){x.strokeStyle="#d8402b";x.lineWidth=8;x.beginPath();x.moveTo(24,y-11);x.lineTo(46,y+11);x.moveTo(46,y-11);x.lineTo(24,y+11);x.stroke()}
  }
  page.map.needsUpdate=true
 }
 var fresh=K.person(0x22a45c,0xfbfaf4),rival=K.person(0x2469d8,0xfbfaf4,null,0x8d5a3a),maker=K.person(0xf06a1c,0x24406a,null,0xd9a47c);
 [fresh,rival,maker].forEach(function(p){p.scale.setScalar(1.28)});
 [fresh,rival].forEach(function(p){K.batch(p.body).box(ink,0.02,0.2,0.24,0.28,0.34,0.03).box(0xffffff,0.02,0.2,0.26,0.23,0.28,0.01).finish()});
 function hoop(color){var a=K.band(color,1),b=K.band(color,1);a.scale.set(1.24,1.2,1.0);b.scale.set(1.24,6,1.0);return function(y,v){a.visible=b.visible=v>0.02;a.position.y=y;b.position.y=y;a.material.opacity=v;b.material.opacity=0.3*v}}
 var green=hoop(0x10a457),blue=hoop(0x1c66e6),white=hoop(0x7a3fe0),ok1=badge(w,"#7CD49C","ok"),ok2=badge(w,"#7CD49C","ok"),oh=badge(w,"#FF6A52","!"),puff=dust(w,0xfff3cf),puff2=dust(w,0xfff3cf);
 var crane=K.crane(2.4,-9.5,10.5,13),red=new T.Color(0xe0402a),pale=new T.Color(0xf4f3ea),none=new T.Color(0xffffff),fine=new T.Color(0x74e39d);
 w.shot=[[0,0.15,1.0,0,8.9,0.36,0.42],[2.3,0.15,1.0,0,8.7,0.36,0.42],[3.15,0.55,0.95,0.2,5.5,0.3,0.36],[3.8,0.55,0.95,0.3,5.7,0.3,0.36],[5.5,0.3,1.0,0,8.2,0.36,0.42],[7.0,0.75,1.1,0,7.6,0.36,0.4],[7.9,0.6,1.1,0,8.0,0.36,0.42],[9.6,0.15,1.0,0,8.9,0.36,0.42]];
 w.at=function(t){
  var rise=over(t/0.7),gone=ramp(t,9.35,0.6),up=t<LIFT?0:t-LIFT,u,k;
  lift.position.y=-2.1*(1-rise)-2.1*gone;
  var y=LOW+(up>0.35?2.2*Math.pow(up-0.35,2)+0.5*(up-0.35):0);block.position.y=y;block.visible=y<6;
  /* three looks: green from the top, blue from below until it stops, violet at the end */
  k=clamp((t-GREEN)/1.05);green(LOW+3*Q*(1-k),between(k)>0?Math.min(1,between(k)*3):0);
  k=(t-BLUE)/(FOUND-BLUE);u=k<=0?0:k<1?Math.min(1,k*5):1-ramp(t,OUT-0.1,0.25);blue(LOW+1.5*Q*ease(k),u*(k>=1?0.75+0.25*Math.sin(t*22):1));
  k=clamp((t-LAST)/1.1);white(LOW+3*Q*k,between(k)>0?Math.min(1,between(k)*3):0);
  for(r=0;r<3;r++){
   u=Math.max(0,1-Math.abs(LOW+(r+0.5)*Q-(LOW+3*Q*k))/0.42)*(k>0&&k<1?1:0);
   skin[r].color.copy(none).lerp(fine,Math.max(u,Math.max(0,1-Math.abs(t-PASS-0.12)/0.32)))
  }
  /* the bad piece: seen, out, into the skip */
  u=ramp(t,FOUND,0.12);bad.material.color.copy(pale).lerp(red,u);bad.material.emissive.copy(red).multiplyScalar(u*(0.28+0.25*Math.sin((t-FOUND)*13))*(t<OUT?1:0.4));
  k=clamp((t-OUT)/0.75);var shove=ease(k/0.32),f=clamp((k-0.26)/0.74);
  if(t<OUT)bad.position.set(0,lift.position.y+LOW+1.5*Q,Q+0.05*u*Math.max(0,Math.sin((t-FOUND)*13)));
  else bad.position.set(lerp(0,2.75,f),lerp(LOW+1.5*Q,0.36,f*f)+1.25*between(f),lerp(Q+0.62*shove,1.55,f));
  bad.rotation.set(f*TAU*0.9,0,-f*TAU);bad.visible=t<9.85;if(t>=9.3)bad.scale.setScalar((Q-0.036)*Math.max(0.01,1-ramp(t,9.3,0.5)));else bad.scale.setScalar(Q-0.036);
  puff2(2.75,0.55,1.55,(t-OUT-0.75)/0.5,0.5);
  /* the builder brings a new one */
  stroll(maker,t,[[0,-6.4,2.35],[3.3,-6.4,2.35],[4.5,0,1.86,PI],[5.05,0,1.86,PI],[5.2,-0.1,2.0],[6.7,-6.4,2.35]]);
  var held=t<PUSH-0.05,give=ramp(t,PUSH-0.3,0.12);k=ramp(t,PUSH-0.05,0.28);
  arms(maker,t<PUSH+0.3&&t>3.2?lerp(-2.95,-1.5,give):maker.arms[0].rotation.x,t<PUSH+0.3&&t>3.2?lerp(-2.95,-1.5,give):maker.arms[1].rotation.x);
  good.visible=t>3.3&&t<LIFT+9;
  if(held)good.position.set(maker.position.x,lerp(1.72,LOW+1.5*Q,give),maker.position.z-0.55*give);
  else good.position.set(0,block.position.y+1.5*Q,lerp(1.31,Q,k));
  good.visible=good.visible&&good.position.y<6;good.material.color.setHex(0xfbfaf4).lerp(fine,Math.max(k*(1-ramp(t,PUSH+0.4,0.4)),Math.max(0,1-Math.abs(t-PASS-0.12)/0.32),t>LAST&&t<LAST+1.1?Math.max(0,1-Math.abs(1.5*Q-3*Q*clamp((t-LAST)/1.1))/0.42):0));
  puff(0,LOW+1.5*Q-0.25,0.86,(t-PUSH-0.2)/0.4,0.42);
  /* the two inspectors: they look, they point, they never fix */
  fresh.position.set(-2.1,0,-0.75);rival.position.set(1.95,0,0.25);
  walk(fresh,t,0);walk(rival,t,0);
  var g1=between((t-GREEN)/1.05),b1=ramp(t,BLUE,0.2)*(1-ramp(t,OUT+0.6,0.3)),joy=ramp(t,PASS+0.05,0.12)*(1-ramp(t,PASS+0.75,0.2)),look=ramp(up,0.5,0.4)*(1-ramp(t,9.3,0.3));
  fresh.rotation.y=1.2;rival.rotation.y=-1.45;
  arms(fresh,-0.85-0.5*g1-1.5*joy,-0.85-1.5*joy);arms(rival,-0.85-1.5*joy,-0.85-0.72*ramp(t,FOUND,0.12)*(1-ramp(t,OUT+0.35,0.2))-1.5*joy);
  [fresh,rival].forEach(function(p,j){p.body.rotation.x=0.1*(j?b1:g1);p.head.rotation.x=0.16*Math.sin(t*2.1+j)*(1-look)-0.5*look;p.position.y=0.2*joy*Math.abs(Math.sin((t-PASS)*9))+(j?0.16*between((t-FOUND)/0.3):0)});
  ok1(fresh.position.x,1.72,fresh.position.z,over((t-GREEN-1.0)/0.25)*(1-ramp(t,BLUE+0.35,0.2)));
  oh(rival.position.x,1.72,rival.position.z,over((t-FOUND)/0.22)*(1-ramp(t,OUT+0.5,0.2)));
  ok2(0,LOW+3*Q+0.12,0,over((t-PASS-0.1)/0.22)*(1-ramp(t,PASS+0.62,0.16))*1.25);
  var L=LAST,s=(t>1.3?"v":"-")+(t>1.8?"v":"-")+(t>L+0.45?"v":t>FOUND?"x":"-")+(t>L+0.75?"v":"-")+(t>L+1.05?"v":"-");ledger(t>9.75?"-----":s);
  k=(t-PASS)/0.14;pass.visible=k>0&&t<9.75;pass.scale.set(1.3*lerp(2.1,1,ease(k)),0.58*lerp(2.1,1,ease(k)),1);pass.rotation.z=0.2;pass.material.opacity=clamp(k*2);
  /* merged: the hook takes it up and away */
  var top=3*Q+0.02;if(t>=LIFT-0.75)crane.hook(0,t<LIFT?LOW+top+4.6*(1-ramp(t,LIFT-0.75,0.7)):Math.min(9,block.position.y+top),0,up>0.35?0.04*Math.sin(up*7):0);else crane.hook(0,9,0,0)
 };
 w.say=function(t){return words[t<BLUE-0.05?0:t<FOUND?1:t<PUSH-0.3?2:t<LAST-0.05?3:t<PASS?4:t<9.6?5:0]};
 return w
}

/* ---------- 3. Any model builds: the robot's model is a cartridge; whichever is in, the wall goes up as drawn ---------- */
function models(words){
 var w=world({sky:0xf2f8ff,ground:0x5f97da,fill:0.8,sun:0xffffff,key:0.55}),S=w.S,K=w.K,BW=0.84,BH=0.43,BD=0.52,WX=-0.55,WZ=-0.45,i,k;
 w.len=11.2;w.best=9.2;
 ground(w,11,5.4,"#2f78c9","#7db4ee","#143e6d",function(x){
  x.strokeStyle="rgba(255,255,255,.2)";x.lineWidth=0.03;x.beginPath();for(i=-5;i<=5;i++){x.moveTo(i,-2.7);x.lineTo(i,2.7)}for(i=-2;i<=2;i++){x.moveTo(-5.5,i);x.lineTo(5.5,i)}x.stroke();
  x.strokeStyle="#e4f3ff";x.lineWidth=0.05;x.beginPath();x.moveTo(WX,0.55);x.lineTo(WX+4*BW,0.55);x.moveTo(WX,0.38);x.lineTo(WX,0.72);x.moveTo(WX+4*BW,0.38);x.lineTo(WX+4*BW,0.72);x.stroke()
 });
 /* the wall: four rows, each brick with its place in the drawing */
 var rows=[[],[],[],[]],bricks=[],lines=[];
 for(k=0;k<4;k++){
  var cells=k%2?[[0.25,0.5],[1,1],[2,1],[3,1],[3.75,0.5]]:[[0.5,1],[1.5,1],[2.5,1],[3.5,1]],q=K.batch(null,K.clear(0xd2ecff,0.95));
  cells.forEach(function(p){
   var x=WX+p[0]*BW,y=(k+0.5)*BH,ww=p[1]*BW,e=0.034;
   [-1,1].forEach(function(a){[-1,1].forEach(function(b){q.box(0xffffff,x,y+a*BH/2,WZ+b*BD/2,ww,e,e).box(0xffffff,x+a*ww/2,y,WZ+b*BD/2,e,BH,e).box(0xffffff,x+a*ww/2,y+b*BH/2,WZ,e,e,BD)})});
   var m=K.solid(rnd(bricks.length+3)>0.5?0xfafbf8:0xe9edee);m.scale.set(ww-0.03,BH-0.03,BD-0.03);m.receiveShadow=true;bricks.push({m:m,x:x,y:y,row:k})
  });
  lines.push(q.finish(true))
 }
 /* the three models: when each goes in, when it starts to lay, how fast, and which bricks */
 var SET=[{n:0,color:0xf4702a,css:"#F4702A",fg:"#101316",at:0.75,lay:1.35,step:0.3,from:0,to:4},{n:1,color:0xfbb401,css:"#FBB401",fg:"#101316",at:3.35,lay:3.75,step:0.135,from:4,to:13},{n:2,color:0xf4f6f4,css:"#F4F6F4",fg:"#101316",at:5.75,lay:6.2,step:0.27,from:13,to:18}],FLY=0.46,END=7.95;
 SET.forEach(function(s){for(i=s.from;i<s.to;i++){bricks[i].t=s.lay+(i-s.from)*s.step;bricks[i].by=s}});
 /* the robot */
 var bot=K.group(-2.35,0,0.55),torso=K.group(0,0.46,0,bot),head=K.group(0,0.98,0,torso),shell=0xeef2f3;bot.rotation.y=-0.05;
 K.batch(bot).box(ink,-0.38,0.16,0,0.26,0.32,1.0).box(ink,0.38,0.16,0,0.26,0.32,1.0).box(0x5b6b7c,-0.38,0.16,0,0.28,0.12,0.7).box(0x5b6b7c,0.38,0.16,0,0.28,0.12,0.7).box(0x39485a,0,0.36,0,0.56,0.2,0.56).finish();
 K.batch(torso).box(shell,0,0.45,0,1.02,0.9,0.66).box(ink,0,0.5,0.32,0.86,0.54,0.05).box(amber,0,0.08,0.005,1.04,0.1,0.67).box(0x39485a,0,0.94,0,0.34,0.12,0.34).finish();
 K.batch(head).box(shell,0,0.26,0,0.72,0.46,0.56).box(ink,0,0.25,0.272,0.58,0.28,0.03).box(0x5b6b7c,-0.39,0.25,0,0.08,0.2,0.2).box(0x5b6b7c,0.39,0.25,0,0.08,0.2,0.2)
  .drum(amber,0,0.58,0,0.36,0.2).box(amber,0,0.49,0.06,0.82,0.05,0.86).box(0xffd35c,0,0.66,0,0.12,0.1,0.6).finish();
 var eyeM=new T.MeshBasicMaterial({color:0x23303a}),eyes=[-1,1].map(function(s){var e=new T.Mesh(K.cube,eyeM);e.scale.set(0.12,0.13,0.02);e.position.set(s*0.14,0.26,0.292);head.add(e);return e});
 var limbs=[-1,1].map(function(s){var a=K.group(s*0.62,0.76,0,torso);K.batch(a).box(0x39485a,0,0,0,0.2,0.22,0.26).box(shell,0,-0.27,0,0.17,0.42,0.19).box(amber,0,-0.52,0,0.19,0.1,0.21).box(ink,0,-0.64,0.05,0.2,0.16,0.26).finish();return a});
 /* the shelf with the cartridges, and the bricks it takes */
 var SHELF={x:-4.15,z:-0.75};
 K.batch().box(ink,SHELF.x-0.56,1.0,SHELF.z,0.07,2.0,0.46).box(ink,SHELF.x+0.56,1.0,SHELF.z,0.07,2.0,0.46).box(0x39485a,SHELF.x,0.06,SHELF.z,1.12,0.1,0.46).box(0x39485a,SHELF.x,0.7,SHELF.z,1.12,0.07,0.46).box(0x39485a,SHELF.x,1.34,SHELF.z,1.12,0.07,0.46).box(0x39485a,SHELF.x,2.0,SHELF.z,1.2,0.07,0.5)
  .box(0x8a6a44,-1.15,0.07,1.75,1.5,0.12,0.9).box(0xfafbf8,-1.55,0.33,1.75,0.66,0.38,0.8).box(0xe9edee,-0.82,0.33,1.75,0.66,0.38,0.8).box(0xfafbf8,-1.2,0.73,1.75,0.7,0.38,0.8).finish();
 SET.forEach(function(s,j){
  s.g=K.group(0,0,0);K.batch(s.g).box(s.color,0,0,0,0.8,0.48,0.2).box(ink,0,-0.235,0,0.6,0.06,0.14).box(0xffffff,0,0.19,0.101,0.7,0.02,0.004).box(ink,0.33,0.19,0.103,0.05,0.05,0.004).finish();
  var l=K.sign(words[s.n].toUpperCase(),0.74,0.3,s.css,s.fg,{k:300,size:0.98,y:0.56});l.position.set(0,-0.02,0.104);s.g.add(l);s.home={x:SHELF.x,y:[1.62,0.98,0.35][j],z:SHELF.z+0.06}
 });
 var spark=wave(w,0xffffff),puff=dust(w,0xffffff),ok=badge(w,"#7CD49C","ok"),glint=K.band(0xe8fbff,1),chest=new T.Vector3(),hand=new T.Vector3(),hold={x:0,y:0,z:0,swing:0};glint.scale.set(2.45,0.8,0.42);
 w.shot=[[0,-3.05,1.15,0.2,5.2,0.2,0.3],[1.15,-2.9,1.15,0.2,5.0,0.2,0.3],[2.0,-0.6,1.05,0,9.3,0.38,0.42],[7.9,-0.5,1.05,0,9.1,0.38,0.42],[9.0,0.0,1.0,0,7.9,0.34,0.4],[10.4,-0.4,1.05,0,8.4,0.34,0.4],[11.2,-3.05,1.15,0.2,5.2,0.2,0.3]];
 w.at=function(t){
  var on=null,swap=1,busy=0,j,u;
  SET.forEach(function(s,j){var end=j<2?SET[j+1].at-0.5:10.15;if(t>=s.at&&t<end)on=s;s.end=end});
  bricks.forEach(function(b){if(t>b.t-0.2&&t<b.t+0.24)busy=1-Math.abs(t-b.t-0.02)/0.24>busy?1-Math.abs(t-b.t-0.02)/0.24:busy});
  /* the robot: dark without a model; a jolt when one goes in; it turns to the wall and throws */
  SET.forEach(function(s){swap=Math.min(swap,t>=s.at?clamp((t-s.at)/0.35):1)});
  var laying=0;SET.forEach(function(s){laying=Math.max(laying,ramp(t,s.lay-0.25,0.2)*(1-ramp(t,s.lay+(s.to-s.from-1)*s.step+0.15,0.25)))});
  var joy=ramp(t,END+0.1,0.15)*(1-ramp(t,9.9,0.25)),jolt=between(swap)*(t<SET[2].at+0.4&&t>=SET[0].at?1:0);
  bot.rotation.y=-0.05+0.85*laying+0.2*joy;torso.position.y=0.46-0.09*jolt+0.05*joy*Math.abs(Math.sin(t*8));torso.scale.y=1-0.06*jolt;torso.rotation.x=0.07*busy;head.rotation.x=on?-0.08*joy:0.22;head.rotation.z=0.14*joy*Math.sin(t*8);head.position.y=0.98+0.05*busy;
  limbs[1].rotation.x=-0.25-2.35*busy*laying-2.7*joy;limbs[0].rotation.x=-0.25-2.35*laying*between((t*2.1)%1)*0.45-2.7*joy;
  eyeM.color.setHex(on?on.color:0x23303a);var blink=on&&(t%2.7)<0.09?0.15:1;eyes.forEach(function(e){e.scale.y=0.13*blink*(on?1:0.3)});
  /* the cartridges: from the shelf into the chest and back */
  torso.updateWorldMatrix(true,false);chest.set(0,0.5,0.37).applyMatrix4(torso.matrixWorld);
  SET.forEach(function(s,j){
   var go=clamp((t-s.at+0.5)/0.5),back=clamp((t-s.end)/0.5),v=go<1?go:1-back,h=ease(v),g=s.g;
   g.position.set(lerp(s.home.x,chest.x,h),lerp(s.home.y,chest.y,h)+0.75*between(v),lerp(s.home.z,chest.z,h)+0.55*between(v));g.rotation.y=bot.rotation.y*h;g.rotation.x=v>0&&v<1?-TAU*h*(go<1?1:-1):0;g.scale.setScalar(1+0.25*between(v))
  });
  j=-1;SET.forEach(function(s,k){if(t>=s.at)j=k});u=j<0?0:(t-SET[j].at)/0.5;spark(chest.x,chest.y,chest.z+0.12,u,1.5);
  /* the drawing first, then brick after brick, thrown to its place */
  var clean=t-10.2,last=null;
  lines.forEach(function(m,r){m.material.opacity=clamp((t-0.05-r*0.1)/0.25)*(1-ramp(t,10.45,0.35))*(0.72+0.28*between((t-END)/0.8));m.visible=m.material.opacity>0.01});
  limbs[1].updateWorldMatrix(true,false);hand.set(0,-0.72,0.1).applyMatrix4(limbs[1].matrixWorld);
  bricks.forEach(function(b,i){
   var u=(t-b.t)/FLY,m=b.m,e=ease(u)*0.35+clamp(u)*0.65;m.visible=u>-0.25&&t<10.6;if(!m.visible)return;
   if(u<=0){m.position.copy(hand);m.rotation.set(0,bot.rotation.y,0)}
   else if(u<1){m.position.set(lerp(hand.x,b.x,e),lerp(1.75,b.y,u*u)+0.95*between(u),lerp(hand.z,WZ,e));m.rotation.set(0,bot.rotation.y*(1-e),-TAU*(1-ease(u)))}
   else{m.position.set(b.x,b.y,WZ);m.rotation.set(0,0,0);last=t-b.t-FLY<0.45?b:last}
   u=Math.max(0,1-(t-b.t-FLY)/0.55)*(t>=b.t+FLY?1:0);m.material.emissive.setHex(b.by.color).multiplyScalar(0.75*u+(t<b.t+FLY?0.25:0));
   m.userData.wide=m.userData.wide||m.scale.x;var fall=clean>0?1-ramp(clean,0.02*(17-i),0.16):1;m.scale.set(m.userData.wide*Math.max(0.01,fall),(BH-0.03)*Math.max(0.01,fall),(BD-0.03)*Math.max(0.01,fall))
  });
  if(last)puff(last.x,last.y-0.2,WZ+0.2,(t-last.t-FLY)/0.42,0.36);else puff(0,0,0,0,1);
  k=clamp((t-END)/0.9);glint.visible=k>0&&k<1;glint.position.set(WX+2*BW,4*BH*k,WZ);glint.material.opacity=Math.min(1,between(k)*2.5);
  ok(WX+2*BW,4*BH+0.12,WZ,over((t-END-0.75)/0.25)*(1-ramp(t,10.0,0.2))*1.25)
 };
 w.say=function(t){return t>=END&&t<10.3?words[3]:words[4]+words[t<SET[1].at-0.5||t>=10.3?0:t<SET[2].at-0.5?1:2].toLowerCase()};
 return w
}

/* ---------- 4. All on record: a job files three cards in the site diary, and the next one starts by reading them ---------- */
function diary(words){
 var w=world({sky:0xf4fff6,ground:0x5fb387,fill:0.62,sun:0xffffff,key:0.42}),S=w.S,K=w.K,L=3.35,D=3.1,N=22,i;
 var LEAVE=2.75,READ=[4.0,4.95,5.9],TURN=9.05,OVER=10.35;
 w.len=10.9;w.best=4.35;
 ground(w,9.6,5.2,"#2c9560","#7fd3a2","#0f4a2b",function(x){x.strokeStyle="rgba(255,255,255,.16)";x.lineWidth=0.03;x.beginPath();for(i=-4;i<=4;i++){x.moveTo(i,-2.6);x.lineTo(i,2.6)}for(i=-2;i<=2;i++){x.moveTo(-4.8,i);x.lineTo(4.8,i)}x.stroke()});
 function high(s){var u=clamp(s/L);return 0.2+0.24*(1-Math.exp(-7*u))*(1-0.62*u)}
 K.batch().box(0x0c3520,0,0.05,0,2*L+0.36,0.1,D+0.3).box(amber,-L-0.05,0.055,-D/2-0.02,0.34,0.12,0.34).box(amber,L+0.05,0.055,-D/2-0.02,0.34,0.12,0.34).box(amber,-L-0.05,0.055,D/2+0.02,0.34,0.12,0.34).box(amber,L+0.05,0.055,D/2+0.02,0.34,0.12,0.34)
  .box(0xe9e4d2,-L/2,0.16,0,L-0.04,0.14,D).box(0xe9e4d2,L/2,0.16,0,L-0.04,0.14,D).box(0xd6cfb8,-L/2,0.13,0.004,L-0.03,0.02,D).box(0xd6cfb8,L/2,0.13,0.004,L-0.03,0.02,D).box(0xd8402b,0.18,0.11,D/2+0.3,0.16,0.02,0.75).finish();
 /* a page, bent by hand: curve(f) works out its shape, f from 0 (lies on the right) to 1 (lies on the left) */
 var X=[],Y=[],A=[];
 function curve(f){
  var x=0,y=0.2,ds=L/N,i,a;
  for(i=0;i<=N;i++){a=PI*ease(clamp(f*1.45-0.45*(1-i/N)));if(i){x+=Math.cos(a)*ds;y+=Math.sin(a)*ds}A[i]=a;X[i]=x;Y[i]=y+(high(i*ds)-0.2)*Math.pow(Math.abs(Math.cos(a)),2)}
 }
 function on(s,out){var u=clamp(s/L)*N,i=Math.min(N-1,Math.floor(u)),k=u-i;out.x=lerp(X[i],X[i+1],k);out.y=lerp(Y[i],Y[i+1],k);out.a=lerp(A[i],A[i+1],k);return out}
 var spot={};
 function sheet(m,s0,s1,z0,z1,lift){                               /* lay a mesh on the page */
  var p=m.geometry.attributes.position,n=p.count/2,i;
  for(i=0;i<n;i++){on(lerp(s0,s1,i/(n-1)),spot);var x=spot.x-Math.sin(spot.a)*lift,y=spot.y+Math.cos(spot.a)*lift;p.setXYZ(i,x,y,z0);p.setXYZ(i+n,x,y,z1)}
  p.needsUpdate=true;m.geometry.computeVertexNormals()
 }
 function paper(){
  var c=document.createElement("canvas"),x=c.getContext("2d");c.width=536;c.height=496;var t=new T.CanvasTexture(c);t.anisotropy=8;
  return {map:t,print:function(n){
   x.fillStyle="#fbf7ea";x.fillRect(0,0,536,496);x.fillStyle="#d9d3bf";for(var i=0;i<9;i++)x.fillRect(30,138+i*38,476,3);
   x.fillStyle="#101316";x.font='800 78px "Big Shoulders Display","Arial Narrow",Impact,sans-serif';x.textBaseline="middle";x.fillText(words[3]+" "+n,30,66);x.fillRect(30,106,476,6);t.needsUpdate=true
  }}
 }
 function leaf(map,side,mirror){
  var g=new T.PlaneGeometry(1,1,N,1);if(mirror){var uv=g.attributes.uv;for(i=0;i<uv.count;i++)uv.setX(i,1-uv.getX(i))}
  var m=new T.Mesh(g,new T.MeshLambertMaterial({map:map,side:side}));m.receiveShadow=true;m.castShadow=true;m.frustumCulled=false;S.add(m);return m
 }
 var p1=paper(),p2=paper(),p3=paper(),left=leaf(p1.map,T.FrontSide),right=leaf(p3.map,T.FrontSide),page=leaf(p2.map,T.FrontSide),back=leaf(p2.map,T.BackSide,true);
 left.castShadow=right.castShadow=false;curve(1);sheet(left,L,0,-D/2,D/2,0);curve(0);sheet(right,0,L,-D/2,D/2,-0.012);
 var notes=[0,1,2].map(function(k){var m=new T.Mesh(new T.PlaneGeometry(1,1,N,1),new T.MeshBasicMaterial({color:[0xe09a00,0x2469d8,0x1a8a4e][k],side:T.DoubleSide}));m.frustumCulled=false;S.add(m);return m});
 /* the cards */
 var CARD=[{color:0xfbb401,css:"#FBB401",s:2.72},{color:0x8cc6ff,css:"#8CC6FF",s:1.67},{color:0x86dca6,css:"#86DCA6",s:0.62}],Z=-0.05;
 CARD.forEach(function(c,k){
  c.g=K.group(0,0,0);K.batch(c.g).box(ink,0,-0.005,0,0.98,0.05,0.86).box(c.color,0,0.012,0,0.93,0.05,0.81).box(c.color,0,-0.012,0,0.93,0.05,0.81).finish();
  var l=K.sign(words[4+k].toUpperCase(),0.88,0.3,null,"#101316",{k:260,size:0.95,y:0.56});l.rotation.x=-PI/2;l.position.set(0,0.042,-0.2);c.g.add(l);
  K.batch(c.g).box(ink,-0.06,0.038,0.08,0.66,0.004,0.05).box(ink,-0.14,0.038,0.2,0.5,0.004,0.05).box(ink,-0.02,0.038,0.32,0.74,0.004,0.05).finish(true);
  c.glow=K.pool(0,0,1.9,1.6,0xffe9a8);c.puff=dust(w,0xffffff)
 });
 var before=K.person(0xf06a1c,0x24406a,null,0xd9a47c),after=K.person(0xfbb401,0xf06a1c,null,0x8d5a3a),ok=badge(w,"#7CD49C","ok");before.scale.setScalar(1.15);after.scale.setScalar(1.15);

 w.shot=[[0,-0.75,0.35,-0.1,8.6,0.3,0.72],[2.6,-0.75,0.35,-0.1,8.3,0.3,0.72],[4.1,-1.5,0.72,0.1,7.0,0.26,0.7],[6.2,-0.6,0.72,0.1,7.0,0.24,0.7],[7.6,0.9,0.5,0.0,7.3,0.24,0.7],[8.9,0.1,0.55,-0.1,8.9,0.28,0.7],[10.4,-0.3,0.45,-0.1,9.0,0.3,0.72],[10.9,-0.75,0.35,-0.1,8.6,0.3,0.72]];
 var first=-1;
 function two(n){return ("0"+(n%100||1)).slice(-2)}
 function floor(x,z){var in1=ramp(L+0.28-Math.abs(x),0,0.22)*ramp(D/2+0.24-Math.abs(z),0,0.2);return in1*high(Math.abs(x))}
 w.at=function(t,round){
  var n=7+(round||0)%60,k,u;w.n=n;if(first!==n){first=n;p1.print(two(n));p2.print(two(n+1));p3.print(two(n+2))}
  /* one job files what it decided, learned and proved, and goes */
  stroll(before,t,[[0,-6.6,-1.98],[0.85,-1.75,-1.98,0.1],[LEAVE,-1.75,-1.98,0.1],[LEAVE+1.15,-6.6,-1.98]]);before.position.y=0;
  var tossing=0;CARD.forEach(function(c,k){c.t=1.0+k*0.42;tossing=Math.max(tossing,1-Math.abs(t-c.t-0.02)/0.2)});tossing=clamp(tossing);
  if(t>0.85&&t<LEAVE)arms(before,-0.5-1.9*tossing-1.6*ramp(t,2.35,0.1)*(1-ramp(t,LEAVE-0.1,0.1)),-0.5-1.9*tossing);else if(t<=0.85){arms(before,-1.25)}
  before.body.rotation.x=0.18*tossing;
  curve(1);
  var hid=ramp(t,OVER-0.1,0.08);
  CARD.forEach(function(c,k){
   var f=clamp((t-c.t)/0.52),read=ramp(t,READ[k]-0.12,0.14)*(1-ramp(t,READ[k]+0.62,0.2)),q=on(c.s,{}),slope=(high(c.s-0.3)-high(c.s+0.3))/0.6;
   var from={x:before.position.x+0.05,y:0.95+0.07*(2-k),z:before.position.z+0.34};c.g.visible=t<OVER-0.05;
   if(t<c.t){c.g.position.set(from.x,from.y,from.z);c.g.rotation.set(0,before.rotation.y-(t<0.85?0:0.1),0);c.g.scale.setScalar(0.55)}
   else{
    c.g.position.set(lerp(from.x,q.x,f),lerp(from.y,q.y+0.04,f*f)+1.0*between(f)+1.35*read,lerp(from.z,Z,f)-0.25*read);c.g.rotation.set(-TAU*(1-ease(f))+0.84*read,-0.2*read,Math.atan(slope)*f*(1-read));c.g.scale.setScalar(lerp(0.55,1,f)*(1+0.12*read))   /* the card he reads rises and turns to you */
   }
   c.puff(q.x,q.y,Z+0.1,(t-c.t-0.52)/0.45,0.62);c.glow.opacity=0.95*read
  });

  /* the next job reads them first, then writes its own plan from them */
  var way=[[0,-6.8,1.02],[2.95,-6.8,1.02],[READ[0]-0.1,-CARD[0].s,1.02,PI],[READ[0]+0.62,-CARD[0].s,1.02,PI],[READ[1]-0.05,-CARD[1].s,1.02,PI],[READ[1]+0.62,-CARD[1].s,1.02,PI],[READ[2]-0.05,-CARD[2].s,1.02,PI],[READ[2]+0.62,-CARD[2].s,1.02,PI],[7.75,2.75,1.02,0.1],[8.35,2.75,1.02,0.1],[9.35,6.8,1.02]];
  stroll(after,t,way);u=ramp(t,7.75,0.12)*(1-ramp(t,8.3,0.1));after.position.y=floor(after.position.x,1.02)+0.22*u*Math.abs(Math.sin((t-7.75)*7));if(u>0)arms(after,-2.7*u);
  var bow=0;READ.forEach(function(r){bow=Math.max(bow,ramp(t,r-0.05,0.15)*(1-ramp(t,r+0.5,0.12)))});after.head.rotation.x=-0.5*bow;after.body.rotation.x=-0.06*bow;
  ok(after.position.x,after.position.y+1.42,1.02,over((t-7.75)/0.22)*(1-ramp(t,8.45,0.2)));
  /* the page that turns */
  var f=clamp((t-TURN)/(OVER-TURN)),lift=0.005+0.085*ramp(f,0.55,0.4)*(1-ramp(t,OVER,0.35));curve(f);sheet(page,0,L,-D/2,D/2,f>0.5?-lift:lift);sheet(back,0,L,-D/2,D/2,f>0.5?-lift:lift);
  notes.forEach(function(m,k){
   var a=0.45,b=[3.0,2.55,2.8][k],z=-0.52+k*0.34,p=ramp(t,6.62+k*0.12,1.0);sheet(m,a,a+(b-a)*1,z,z+0.12,lift+0.012);m.visible=p>0.01&&f<0.62;m.geometry.setDrawRange(0,Math.round(N*p)*6)
  });
  if(hid>=1)CARD.forEach(function(c){c.g.visible=false})
 };
 w.say=function(t){return t<2.95?words[0].replace("#",two(w.n||7)):t<6.6?words[1].replace("#",two((w.n||7)+1)):t<TURN+0.2?words[2].replace("#",two((w.n||7)+1)):words[0].replace("#",two((w.n||7)+1))};
 return w
}

/* ---------- the windows: one renderer, four pictures ---------- */
var SCENES=[night,inspection,models,diary],START=[0,0.85,0.35,0.6],R=null,dpr=1,sized="",plain=false,late=0,frame=0,last=0,fixed=false,playing=true,turnNo=0;
var button=fence.querySelector(".wn-play"),still=window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)");
var panes=[].map.call(fence.querySelectorAll(".wn-glass"),function(box,i){return {box:box,i:i,time:START[i],round:0,near:false,seen:false,px:0,py:0,tx:0,ty:0,label:box.querySelector(".wn-say")}});
function size(){
 if(!R)return;dpr=plain?1:Math.max(1.5,Math.min(2,window.devicePixelRatio||1));var mw=1,mh=1;
 panes.forEach(function(p){p.W=p.box.clientWidth;p.H=p.box.clientHeight;mw=Math.max(mw,p.W);mh=Math.max(mh,p.H)});
 var now=[dpr,mw,mh].join();if(now!==sized){sized=now;R.setPixelRatio(dpr);R.setSize(mw,mh,false)}
 panes.forEach(function(p){
  if(!p.scene)return;var a=Math.floor(p.W*dpr),b=Math.floor(p.H*dpr);p.scene.key.castShadow=!plain;
  if(p.cv.width!==a||p.cv.height!==b){p.cv.width=a;p.cv.height=b;draw(p,p.time)}   /* a new size empties a canvas, so draw it again, in view or not */
 })
}
function draw(p,t){
 var w=p.scene,g=p.g,v=w.view;if(!w||!p.W||!p.H)return;
 w.at(t,p.round);ride(v,t,w.shot);v.psi+=0.16*p.px;v.tilt=clamp(v.tilt+0.07*p.py);
 if(p.W/p.H>1.95)v.w*=p.W/p.H/1.95;                                /* a wide window shows more at the sides, not less above */
 aim(w.C,v,p.W,p.H);if(w.sky)w.sky(v,p.H/p.W,t);
 R.setViewport(0,0,p.W,p.H);R.render(w.S,w.C);
 g.globalCompositeOperation="copy";g.drawImage(R.domElement,0,R.domElement.height-p.cv.height,p.cv.width,p.cv.height,0,0,p.cv.width,p.cv.height);
 if(w.fade)p.cv.style.opacity=(1-w.fade(t)).toFixed(3);
 var said=w.say(t);if(p.said!==said){p.said=said;p.label.textContent=said}
 if(!p.live){p.live=true;p.box.classList.add("on")}
}
function step(now){
 frame=0;var dt=last?(now-last)/1000:0;
 if(last){late=dt>0.042?late+1:Math.max(0,late-2);if(late>40&&!plain){plain=true;size()}}
 last=now;dt=Math.min(0.1,dt);turnNo++;
 panes.forEach(function(p){
  if(!p.scene||!p.seen)return;p.time+=dt;if(p.time>=p.scene.len){p.time-=p.scene.len;p.round++}
  p.px+=(p.tx-p.px)*Math.min(1,dt*7);p.py+=(p.ty-p.py)*Math.min(1,dt*7);
  if(!plain||(turnNo+p.i)%2)draw(p,p.time)                        /* a slow computer draws two of the four at a time */
 });
 frame=requestAnimationFrame(step)
}
function play(){
 var run=playing&&!fixed&&!document.hidden&&panes.some(function(p){return p.scene&&p.seen});
 if(run){if(!frame){last=0;frame=requestAnimationFrame(step)}}else{cancelAnimationFrame(frame);frame=0;last=0}
 if(button){button.hidden=!panes.some(function(p){return p.scene});button.setAttribute("aria-label",(playing?"Pause":"Play")+" the four windows");button.dataset.state=playing?"on":"off"}
}
function rest(p){if(p.scene&&!playing){p.time=p.scene.best;draw(p,p.time)}}
function settle(){playing=!(still&&still.matches);panes.forEach(rest);play()}
function open(p){
 if(p.scene)return;p.scene=SCENES[p.i](WORDS[p.i]);p.cv=p.box.querySelector("canvas");p.g=p.cv.getContext("2d");
 R.compile(p.scene.S,p.scene.C);size();rest(p);play()
}
/* build them one by one in quiet moments: the first picture of a scene is slow, and nobody should have to wait for it on arrival */
function prepare(i){
 if(i>=panes.length)return;var next=function(){open(panes[i]);prepare(i+1)};
 if(window.requestIdleCallback)requestIdleCallback(next,{timeout:1200});else setTimeout(next,300)
}
function begin(){
 try{R=new T.WebGLRenderer({antialias:true,alpha:true})}catch(e){return}
 R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;
 if(button)button.onclick=function(){playing=!playing;play()};
 var seen=new IntersectionObserver(function(es){es.forEach(function(e){panes.forEach(function(p){if(p.box===e.target){p.seen=e.isIntersecting;if(p.seen)open(p)}})});play()},{rootMargin:"60px"});
 panes.forEach(function(p){
  seen.observe(p.box);var card=p.box.closest(".wn");                 /* the mouse moves your head a little: you look in from another side */
  card.addEventListener("pointermove",function(e){if(e.pointerType==="touch")return;var r=card.getBoundingClientRect();p.tx=-2*((e.clientX-r.left)/r.width-0.5);p.ty=2*((e.clientY-r.top)/r.height-0.5)});
  card.addEventListener("pointerleave",function(){p.tx=p.ty=0})
 });
 fence.show=function(i,t,round){                                   /* one moment of one window, always at full quality */
  fixed=true;play();var p=panes[i];if(plain){plain=false;size()}open(p);p.px=p.py=0;p.round=round||0;p.time=t===undefined?p.scene.best:t;draw(p,p.time)
 };
 settle();prepare(0);
 if(still&&still.addEventListener)still.addEventListener("change",settle);
 document.addEventListener("visibilitychange",play);
 if(window.ResizeObserver)new ResizeObserver(size).observe(fence);else window.addEventListener("resize",size)
}
lettered(begin)
})();
