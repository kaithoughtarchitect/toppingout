(function(){
/* What the site's 3D scenes are made of: rooms, a crane, people, light and signs. Each scene takes its own set, siteKit(THREE, scene).
   Needs Three.js r128. scripts/docs_scenes.py puts this file, film.js and windows.js together into look/scenes.js. */

/* ---------- numbers, times and colours ---------- */
function clamp(x){return x<0?0:x>1?1:x}
function ease(x){x=clamp(x);return x*x*(3-2*x)}
function lerp(a,b,u){return a+(b-a)*u}
function ramp(t,start,length){return ease((t-start)/length)}
function over(x){x=clamp(x);var c=1.9;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)}   /* arrives a little too far, and settles */
function rnd(k){var s=Math.sin(k*127.1+11.7)*43758.5453;return s-Math.floor(s)}
function mix(a,b,u){return Math.round(lerp(a>>16,b>>16,u))*65536+Math.round(lerp((a>>8)&255,(b>>8)&255,u))*256+Math.round(lerp(a&255,b&255,u))}
function css(c){return "#"+("00000"+c.toString(16)).slice(-6)}
/* Up, across, down. Where a load is between two points, u from 0 to 1. */
function carry(a,b,h,top,u,out){
 var k=ramp(u,0.16,0.62);
 out.x=lerp(a.x,b.x,k);out.z=lerp(a.z,b.z,k);out.y=lerp(lerp(a.y,top,ramp(u,0,0.38)),b.y,ramp(u,0.66,0.34));
 out.swing=Math.sin((u-0.15)*Math.PI*2.6)*0.1*ramp(u,0.12,0.2)*(1-ramp(u,0.68,0.32))*(a.x<b.x?-1:1);return out
}
/* Point a camera. v says at what (x, y, z), how much fits across (w), from which side (psi) and how steeply (tilt). */
function aim(C,v,W,H){
 var c=Math.cos(v.psi),s=Math.sin(v.psi),e=Math.cos(v.tilt),h=v.w*H/W;
 C.position.set(v.x-s*e*40,v.y+Math.sin(v.tilt)*40,v.z+c*e*40);C.lookAt(v.x,v.y,v.z);
 C.left=-v.w/2;C.right=v.w/2;C.top=h/2;C.bottom=-h/2;C.updateProjectionMatrix();C.updateMatrixWorld()
}
/* the letters on rooms and signs are the site's own, so wait for them, but not for long */
function lettered(fn){
 var here=false,go=function(){if(!here){here=true;fn()}};
 if(document.fonts&&document.fonts.load)document.fonts.load('800 40px "Big Shoulders Display"').then(go,go);
 setTimeout(go,1200)
}

function siteKit(T,S){
"use strict";
var PI=Math.PI,TAU=PI*2,ink=0x101316,amber=0xFBB401,gold=0xffcf45,ochre=0xc07812,steel=0x51637a,navy=0x203047,RW=1.25,RH=0.86,RD=1.7;   /* a room is RW wide, RH high and RD deep */
function vec(x,y,z){return new T.Vector3(x,y,z)}
function group(x,y,z,parent){var p=new T.Group();p.position.set(x,y,z);(parent||S).add(p);return p}

/* ---------- parts ---------- */
var paint=new T.MeshLambertMaterial({vertexColors:true}),bright=paint.clone();   /* bright: yellow steel, which keeps a little of its own light at night */
var cube=new T.BoxGeometry(1,1,1),round=new T.CylinderGeometry(0.5,0.5,1,14),cone=new T.CylinderGeometry(0,0.5,1,9);
var tint=new T.Color(),vertical=vec(0,1,0),forward=vec(0,0,1);
function batch(parent,material){                                   /* the fixed parts of one object, drawn in one go */
 var pos=[],norm=[],col=[],idx=[],q=new T.Quaternion(),v=vec(0,0,0);
 function part(shape,c,x,y,z,w,h,d){
  var first=pos.length/3,a=shape.attributes,index=shape.index.array;tint.set(c);
  for(var i=0;i<a.position.count;i++){
   v.fromBufferAttribute(a.position,i);v.set(v.x*w,v.y*h,v.z*d).applyQuaternion(q);pos.push(x+v.x,y+v.y,z+v.z);
   v.fromBufferAttribute(a.normal,i).applyQuaternion(q);norm.push(v.x,v.y,v.z);col.push(tint.r,tint.g,tint.b)
  }
  for(var j=0;j<index.length;j++)idx.push(first+index[j])
 }
 var self={
  box:function(c,x,y,z,w,h,d,angle){q.setFromAxisAngle(forward,angle||0);part(cube,c,x,y,z,w,h,d);return self},
  drum:function(c,x,y,z,r,h,shape){q.set(0,0,0,1);part(shape||round,c,x,y,z,2*r,h,2*r);return self},
  bar:function(c,x,y,z,X,Y,Z,r,cylinder){
   v.set(X-x,Y-y,Z-z);var len=v.length();q.setFromUnitVectors(vertical,v.normalize());
   part(cylinder?round:cube,c,(x+X)/2,(y+Y)/2,(z+Z)/2,r,len,r);return self
  },
  finish:function(flat){
   var geo=new T.BufferGeometry();
   geo.setAttribute("position",new T.Float32BufferAttribute(pos,3));geo.setAttribute("normal",new T.Float32BufferAttribute(norm,3));
   geo.setAttribute("color",new T.Float32BufferAttribute(col,3));geo.setIndex(idx);
   var m=new T.Mesh(geo,material||paint);m.castShadow=m.receiveShadow=!flat;(parent||S).add(m);return m
  }
 };
 return self
}
function unlit(c){return new T.MeshBasicMaterial({color:c,vertexColors:true})}
function clear(c,o){return new T.MeshBasicMaterial({color:c,opacity:o,transparent:true,depthWrite:false,vertexColors:true})}
var halo=document.createElement("canvas");halo.width=halo.height=64;
(function(c){
 var a=c.createRadialGradient(32,32,0,32,32,32);
 a.addColorStop(0,"rgba(255,255,255,1)");a.addColorStop(0.35,"rgba(255,255,255,.42)");a.addColorStop(1,"rgba(255,255,255,0)");
 c.fillStyle=a;c.fillRect(0,0,64,64)
})(halo.getContext("2d"));
var soft=new T.CanvasTexture(halo);
function flare(parent,x,y,z,r,c){
 var m=new T.SpriteMaterial({map:soft,color:c,depthWrite:false,blending:T.AdditiveBlending,transparent:true,opacity:0}),p=new T.Sprite(m);
 p.scale.set(r,r,1);p.position.set(x,y,z);(parent||S).add(p);m.spot=p;return m
}
var plane=new T.PlaneGeometry(1,1);
function pool(x,z,w,d,c){                                          /* light lying on the ground */
 var m=new T.MeshBasicMaterial({map:soft,color:c,transparent:true,opacity:0,depthWrite:false,blending:T.AdditiveBlending}),p=new T.Mesh(plane,m);
 p.rotation.x=-PI/2;p.position.set(x,0.012,z);p.scale.set(w,d,1);S.add(p);return m
}
function strut(m,ax,ay,az,bx,by,bz,r){                             /* stretch a bar between two moving points */
 var v=strut.v||(strut.v=vec(0,0,0));v.set(bx-ax,by-ay,bz-az);var len=v.length()||0.001;
 m.position.set((ax+bx)/2,(ay+by)/2,(az+bz)/2);m.quaternion.setFromUnitVectors(vertical,v.multiplyScalar(1/len));m.scale.set(r,len,r)
}
function solid(c,shape){var m=new T.Mesh(shape||cube,new T.MeshLambertMaterial({color:c}));m.castShadow=true;S.add(m);return m}
function band(c,o){
 var m=clear(c,o),b=batch(null,m);
 [-1,1].forEach(function(s){b.box(0xffffff,0,0,s*(RD/2+0.09),RW+0.26,0.085,0.07).box(0xffffff,s*(RW/2+0.09),0,0,0.07,0.085,RD+0.22)});
 return b.finish(true)
}

/* ---------- a room: first lines, then walls, then light ---------- */
var glass=unlit(0x2a3b4e),lit=unlit(0xffdf9e),plates=[];
function plate(text,bg,fg){
 var c=document.createElement("canvas"),x=c.getContext("2d");c.width=c.height=128;
 x.fillStyle=bg;x.fillRect(0,0,128,128);x.fillStyle=fg;x.textAlign="center";x.textBaseline="middle";
 x.font='800 104px "Big Shoulders Display","Arial Narrow",Impact,sans-serif';x.fillText(text,64,71);
 var t=new T.CanvasTexture(c);t.anisotropy=8;return t
}
function wires(parent,c,w,h,d){
 var b=batch(parent,clear(c,0.8)),r=0.04;
 [-1,1].forEach(function(s){
  [0,h].forEach(function(y){b.box(0xffffff,0,y,s*d/2,w+r,r,r).box(0xffffff,s*w/2,y,0,r,r,d+r)});
  [-1,1].forEach(function(z){b.box(0xffffff,s*w/2,h/2,z*d/2,r,h,r)})
 });
 return b.finish(true)
}
function room(n){
 var p=group(0,0,0),shell=group(0,0,0,p),wall=0xc9d3d9,b=batch(shell),w=batch(shell,glass),i,j;
 b.box(wall,0,0.43,0,RW,RH,RD).box(0x536279,0,0.05,0,RW+0.015,0.1,RD+0.015).box(0xe8eef0,0,0.8,0,RW+0.02,0.08,RD+0.02).box(0x8c9cae,0,0.862,0,RW-0.16,0.02,RD-0.16);
 [-1,1].forEach(function(s){
  b.box(navy,s*(RW/2+0.004),0.45,0,0.012,0.54,RD-0.2);b.box(wall,s*(RW/2+0.008),0.45,0,0.016,0.6,0.13);
  for(i=0;i<2;i++)for(j=0;j<2;j++)w.box(i===j?0xffcb85:0xfff3cf,s*(RW/2+0.012),0.45,(i-0.5)*0.8+(j-0.5)*0.36,0.012,0.4,0.3)
 });
 b.box(navy,0.3,0.45,RD/2+0.004,0.5,0.54,0.012);w.box(0xffe6be,0.3,0.45,RD/2+0.012,0.42,0.42,0.012);
 var face=plate(n,"#FBB401","#101316"),no=new T.Mesh(plane,new T.MeshLambertMaterial({map:face,emissive:0xffffff,emissiveMap:face}));plates.push(no.material);no.position.set(-0.29,0.45,RD/2+0.014);no.scale.set(0.52,0.52,1);shell.add(no);
 p.shell=shell;p.body=b.finish();p.glass=w.finish(true);
 p.wire=wires(p,0x9fe6ff,RW,RH,RD);
 p.air=new T.Mesh(cube,new T.MeshBasicMaterial({color:0x3f9cff,transparent:true,depthWrite:false}));p.air.position.y=RH/2;p.air.scale.set(RW,RH,RD);p.add(p.air);
 p.tag=new T.Mesh(plane,new T.MeshBasicMaterial({map:plate(n,"#123a63","#bdeaff"),transparent:true}));p.tag.position.set(-0.29,0.45,RD/2+0.03);p.tag.scale.set(0.52,0.52,1);p.add(p.tag);
 return p
}
/* lines: how clear the drawing is. walls: how high they are. on: the light. yours: the drawing is gold, it waits for an answer */
function look(p,lines,walls,on,yours){
 p.shell.visible=walls>0.01;p.shell.scale.y=Math.max(0.01,walls);
 p.glass.material=on?lit:glass;
 var l=lines*(1-ease((walls-0.55)/0.45));
 p.wire.visible=p.air.visible=p.tag.visible=l>0.01;p.wire.material.opacity=l;p.air.material.opacity=0.3*l;p.tag.material.opacity=Math.min(1,l*1.3)*(walls>0.5?0:1);
 p.wire.material.color.setHex(yours?0xffd24d:0x9fe6ff);p.air.material.color.setHex(yours?0xffa800:0x3f9cff)
}

/* ---------- a crane: hook(x, y, z, swing) hangs the hook there and turns the arm to match ---------- */
function crane(MX,MZ,ARM,REACH){
 var mast=group(MX,0,MZ),boom=group(0,ARM,0,mast),trolley=group(1,-0.05,0,boom),cranePaint=paint.clone();
 (function(){
  var b=batch(mast,cranePaint),i,s,y,x0,x1,n=Math.floor((ARM-0.52)/0.44),m=Math.round(REACH*3.37);
  b.box(steel,0,0.12,0,1.1,0.24,1.0).box(ink,0,0.31,0,0.82,0.16,0.76);
  [-1,1].forEach(function(s){[-1,1].forEach(function(z){b.box(z>0?amber:ochre,s*0.21,0.3+(ARM-0.5)/2,z*0.2,0.085,ARM-0.5,0.085)})});
  for(i=0;i<n;i++){
   y=0.38+i*0.44;s=i%2?1:-1;
   b.bar(ochre,-0.21,y,s*0.2,-0.21,y+0.44,-s*0.2,0.06).bar(amber,s*0.2,y,0.2,-s*0.2,y+0.44,0.2,0.06).box(amber,0,y,0.2,0.48,0.05,0.05)
  }
  b.box(ink,0,ARM-0.3,0,0.8,0.14,0.66).box(amber,0,ARM-0.2,0,0.84,0.08,0.7);b.finish();
  b=batch(boom,cranePaint);
  b.box(amber,0,0.18,0,0.62,0.43,0.52).box(amber,-0.95,0.14,0,1.6,0.2,0.42).box(ink,-1.05,0.02,0,1.3,0.07,0.4).box(amber,-0.76,0.36,0,0.55,0.27,0.39);
  for(i=0;i<3;i++)b.box(0x526177,-1.68+0.17*i,-0.02,0,0.16,0.6,0.5);
  b.bar(amber,-0.2,0.24,0,0,1.3,0,0.085).bar(gold,0.24,0.24,0,0,1.3,0,0.072);
  [-1.7,Math.round(REACH*3.6)/10,Math.round(REACH*7.75)/10].forEach(function(x){b.bar(0x263244,0,1.28,0,x,x<0?0.25:0.36,0,0.034)});
  b.box(gold,REACH/2,0.37,0,REACH,0.066,0.075);
  [-1,1].forEach(function(z){
   b.box(z>0?amber:ochre,REACH/2,0.04,0.16*z,REACH,0.083,0.068);
   for(i=0;i<m;i++){x0=REACH*i/m;x1=REACH*(i+1)/m;b.bar(z>0?amber:ochre,i%2?x0:x1,0.36,0,i%2?x1:x0,0.045,0.16*z,0.046)}
  });
  b.box(amber,REACH,0.09,0,0.12,0.22,0.4).box(ink,0.29,-0.14,0.34,0.45,0.48,0.39).box(amber,0.29,-0.32,0.34,0.48,0.15,0.41).box(gold,0.29,0.1,0.34,0.52,0.07,0.46);b.finish();
  b=batch(trolley,cranePaint);b.box(ink,0,0,0,0.39,0.15,0.4).box(amber,0,0.02,0.202,0.28,0.09,0.02);b.finish()
 })();
 var cab=unlit(0xffeb9c);(function(){var b=batch(boom,cab);b.box(0xffffff,0.29,-0.079,0.536,0.35,0.24,0.016).box(0xffcf8a,0.518,-0.079,0.34,0.016,0.24,0.29);b.finish(true)})();
 var red=flare(boom,0,1.36,0.09,0.8,0xff2914);
 var grip=group(0,0,0),rope=new T.MeshBasicMaterial({color:0x192235}),cables=[new T.Mesh(cube,rope),new T.Mesh(cube,rope)];S.add(cables[0],cables[1]);
 (function(){
  var b=batch(grip,cranePaint);b.box(amber,0,0.035,0,1.01,0.07,0.12).box(ink,0,0.5,0,0.21,0.22,0.19).box(amber,0,0.5,0,0.23,0.11,0.21);
  [-1,1].forEach(function(s){b.bar(0x303d50,0,0.44,0,s*0.45,0.05,0,0.034).box(ochre,s*0.43,0.035,0,0.065,0.055,1.15)});b.finish()
 })();
 /* Hang the hook at a point, and turn the arm so that it hangs from there. */
 function hook(x,y,z,swing){
  var a=Math.atan2(z-MZ,x-MX),r=Math.min(REACH-0.2,Math.hypot(x-MX,z-MZ)),end=hook.v||(hook.v=vec(0,0,0));
  boom.rotation.y=-a;trolley.position.x=r;
  var tx=MX+Math.cos(a)*r,tz=MZ+Math.sin(a)*r;
  grip.position.set(x+swing,y,z);grip.rotation.set(0,0,-swing*0.5);
  for(var i=0;i<2;i++){
   var o=i?0.068:-0.068;end.set(o,0.56,0).applyQuaternion(grip.quaternion).add(grip.position);
   strut(cables[i],tx+o,ARM-0.08,tz,end.x,end.y,end.z,0.028)
  }
 }
 return {hook:hook,paint:cranePaint,cab:cab,red:red,rope:rope}
}

/* ---------- the flag: fly(t, up) waves it; up, the seconds since the last beam, lets it rise ---------- */
function flag(parent,x,y,z){
 var g=group(x,y,z,parent),geo=new T.PlaneGeometry(1.15,0.66,14,1),c=document.createElement("canvas"),p=c.getContext("2d");c.width=230;c.height=132;
 batch(g).box(ink,0,0.72,0,0.055,1.44,0.055).drum(amber,0,1.48,0,0.06,0.1).finish();
 p.fillStyle="#FBB401";p.fillRect(0,0,230,132);p.fillStyle="#101316";p.fillRect(0,0,230,9);p.fillRect(0,123,230,9);
 p.strokeStyle="#101316";p.lineWidth=17;p.beginPath();p.moveTo(74,70);p.lineTo(103,97);p.lineTo(160,37);p.stroke();
 geo.translate(0.575,0,0);
 var cloth=new T.Mesh(geo,new T.MeshLambertMaterial({map:new T.CanvasTexture(c),side:T.DoubleSide})),at=geo.attributes.position,rest=at.array.slice();cloth.position.set(0.03,1.08,0);cloth.castShadow=true;g.add(cloth);
 return function(t,up){
  g.visible=up>0;g.scale.y=Math.max(0.01,over(up/0.45));cloth.scale.x=Math.max(0.01,ease((up-0.25)/0.45));
  for(var i=0;i<at.count;i++){var fx=rest[i*3];at.setZ(i,0.13*fx*Math.sin(5.2*fx-6*t));at.setY(i,rest[i*3+1]+0.05*fx*Math.sin(4.5*fx-6*t+1))}
  at.needsUpdate=true
 }
}

/* ---------- people: legs, body, head and arms turn on their own; they look along +z ---------- */
function person(hat,vest,parent,skin){
 var p=group(0,0,0,parent),b;skin=skin||0xc08a62;
 p.legs=[-1,1].map(function(s){var l=group(s*0.075,0.4,0,p);batch(l).box(0x1b2430,0,-0.2,0,0.11,0.4,0.16).finish();return l});
 p.body=group(0,0.38,0,p);batch(p.body).box(vest,0,0.18,0,0.34,0.36,0.22).box(0xeef3e4,0,0.15,0,0.35,0.07,0.23).finish();
 p.head=group(0,0.38,0,p.body);b=batch(p.head);b.box(skin,0,0.09,0,0.19,0.18,0.18);
 if(hat)b.drum(hat,0,0.23,0,0.15,0.13).box(hat,0,0.17,0.05,0.3,0.035,0.36);else b.box(0x4a3426,0,0.19,-0.01,0.21,0.06,0.2).box(0x4a3426,0,0.13,-0.08,0.2,0.14,0.05);
 b.finish();
 p.arms=[-1,1].map(function(s){var a=group(s*0.215,0.33,0,p.body);batch(a).box(vest,0,-0.1,0,0.1,0.22,0.12).box(skin,0,-0.25,0,0.09,0.1,0.1).finish();return a});
 return p
}
/* a text on a plate: size in units, letters as high as a share of the plate */
function sign(text,w,h,bg,fg,o){
 o=o||{};var k=o.k||180,c=document.createElement("canvas"),x=c.getContext("2d");c.width=Math.round(w*k);c.height=Math.round(h*k);
 if(bg){x.fillStyle=bg;x.fillRect(0,0,c.width,c.height)}
 if(o.edge){x.strokeStyle=o.edge;x.lineWidth=k*0.05;x.strokeRect(k*0.045,k*0.045,c.width-k*0.09,c.height-k*0.09)}
 if(o.draw)o.draw(x,c.width,c.height,k);
 if(text){x.fillStyle=fg;x.textAlign="center";x.textBaseline="middle";x.font=(o.font||'800 PXpx "Big Shoulders Display","Arial Narrow",Impact,sans-serif').replace("PX",Math.round(c.height*(o.size||0.72)));x.fillText(text,c.width/2,c.height*(o.y||0.55),c.width*0.92)}
 var t=new T.CanvasTexture(c);t.anisotropy=8;
 var m=new T.Mesh(plane,o.lit?new T.MeshLambertMaterial({map:t,transparent:!bg}):new T.MeshBasicMaterial({map:t,transparent:true}));m.scale.set(w,h,1);m.ink=x;m.map=t;return m
}
return {vec:vec,group:group,paint:paint,bright:bright,cube:cube,round:round,cone:cone,plane:plane,batch:batch,unlit:unlit,clear:clear,soft:soft,
 flare:flare,pool:pool,strut:strut,solid:solid,band:band,glass:glass,lit:lit,plates:plates,plate:plate,wires:wires,room:room,look:look,crane:crane,flag:flag,person:person,sign:sign}
}
/* The bot runs a board. One line in 3D: a job is a room that passes four gates and goes up on the building, beside the
   chat that steers it. Everything on screen follows from the time alone, so pausing, the still picture and the tests all
   call the same at(t). Built from kit.js; its words and times come from scripts/docs_scenes.py. */
(function(){
"use strict";
var root=document.getElementById("oj"),box=document.getElementById("ln-box");
if(!root||!box)return;
var D={"go":1.8,"added":15.95,"end":21.6,"beam":[18.2,19.0],"call":6,"chat":[0.15,0.95,1.8,8.4,12.0,13.6,15.95,17.6,18.15],"caps":[[0,"You say what you want","It cuts that into jobs"],[1.8,"You type go","One word for the whole board"],[2.55,"Plan","A rival model reads it first"],[3.8,"Build","The test first, then the code"],[5.25,"Inspect","Fresh eyes, then a rival"],[6.65,"Merge","Only when every check is green"],[8.3,"Then the next","Day and night, one job at a time"],[11.95,"It asks you","And carries on with job 08"],[13.7,"You answer","And that one goes in too"],[15.9,"One goal is short","So it adds a job"],[17.55,"All goals met","You try it, and top it out"]],"clock":[[0,17.5],[1.8,18.2],[7.65,26.2],[11.9,81.6],[13.75,82.3],[15.95,105.5],[17.5,111.5],[19.0,138.9],[21.6,139.4]],"cam":{"wide":[[0,1.3,1.5,0.5,18.4,0.56],[1.8,1.1,1.5,0.5,17.4,0.55],[2.75,"job",1.5,0.35,7.9,0.62],[7.3,"job",1.5,0.35,7.9,0.52],[8.4,6.2,2.4,0,11.4,0.5],[9.3,2.3,1.6,0.4,17.0,0.53],[11.7,2.0,1.6,0.4,16.6,0.5],[12.5,-1.6,1.3,1.3,11.6,0.5],[13.8,-1.3,1.3,1.3,11.2,0.48],[14.7,3.4,1.8,0.4,14.8,0.5],[15.9,4.6,2.0,0.3,13.2,0.5],[17.4,6.2,2.5,0.2,12.0,0.48],[19.0,7.2,2.95,0,10.8,0.42],[21.6,7.2,3.0,0,10.0,0.33]],"phone":[[0,3.2,1.7,0.4,14.5,0.56],[1.8,3.0,1.7,0.4,13.8,0.55],[2.75,"job",1.35,0.35,5.9,0.62],[7.3,"job",1.35,0.35,5.9,0.52],[8.4,6.6,2.3,0,8.8,0.5],[9.3,4.4,1.7,0.3,12.6,0.53],[11.7,4.3,1.7,0.3,12.4,0.5],[12.5,-2.0,1.2,1.6,7.9,0.5],[13.8,-1.8,1.2,1.6,7.7,0.48],[14.7,5.0,1.9,0.3,11.4,0.5],[15.9,5.8,2.1,0.2,10.4,0.5],[17.4,6.9,2.6,0.1,9.4,0.48],[19.0,8.1,3.5,0,8.7,0.42],[21.6,8.2,3.6,0,8.3,0.33]]},"jobs":[{"n":"01","s":1.9,"k":[2.7,3.55,3.95,5.0,5.4,6.4,6.8,7.3],"e":7.65,"l":8.4},{"n":"02","s":7.95,"e":8.85,"l":9.25},{"n":"03","s":8.85,"e":9.6,"l":9.95},{"n":"04","s":9.55,"e":10.25,"l":10.6},{"n":"05","s":10.2,"e":10.85,"l":11.2},{"n":"06","s":10.8,"e":11.45,"l":11.8},{"n":"07","s":11.3,"ask":12.0,"ans":13.7,"e":14.45,"l":14.95},{"n":"08","s":12.2,"e":13.1,"l":13.5},{"n":"09","s":14.45,"e":15.1,"l":15.45},{"n":"10","s":15.05,"e":15.65,"l":16.0},{"n":"11","s":16.3,"e":17.1,"l":17.5}],"gates":[{"name":"Plan","light":5814783},{"name":"Build","light":16757575},{"name":"Inspect","light":8257440},{"name":"Merge","light":10216330}],"goals":[{"start":3,"start0":0,"target":12,"unit":"checks","marks":[[9.48,8],[10.13,12]]},{"start":9,"start0":0,"target":22,"unit":"checks","marks":[[10.73,18],[14.33,22]]},{"start":31,"start0":0,"target":40,"unit":"changes","marks":[[11.33,40]]},{"start":95,"start0":95,"target":60,"unit":"s","marks":[[8.73,71],[16.98,60]]}],"first":"Job 01 &middot; Catalogue import","merged":"Job 01 &middot; merged","callLabel":"Job 07 &middot; your call","addedLabel":"+ Job 11","stamp":"Topped out"},T=window.THREE,PI=Math.PI,TAU=PI*2,R;
try{R=new T.WebGLRenderer({antialias:true,alpha:true})}
catch(e){root.classList.add("ln-flat");return}
var sky=document.createElement("canvas"),g=sky.getContext("2d");
box.insertBefore(R.domElement,box.firstChild);box.insertBefore(sky,box.firstChild);
R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;
var S=new T.Scene(),C=new T.OrthographicCamera(-1,1,1,-1,0.1,90),W=0,H=0,phone=false;
var ink=0x101316,amber=0xFBB401,gold=0xffcf45,ochre=0xc07812;
var K=siteKit(T,S),vec=K.vec,group=K.group,paint=K.paint,bright=K.bright,cube=K.cube,cone=K.cone,plane=K.plane,batch=K.batch,
 unlit=K.unlit,flare=K.flare,pool=K.pool,strut=K.strut,solid=K.solid,band=K.band,lit=K.lit,plates=K.plates,wires=K.wires,room=K.room,look=K.look;

/* ---------- when everything happens ---------- */
var GATE=[-5.4,-2.7,0,2.7],IN=-10.4,OUT=4.7,RAIL=0.34;            /* along the line */
var BX=8.15,PX=1.34,PY=0.89,BASE=0.24,RW=1.25,RH=0.86,RD=1.7;     /* the building, and a room */
var PAD={x:-3.75,y:0.16,z:2.95},REAR={x:5.35,y:0.16,z:2.95};    /* where a call of yours waits, and where the crane then takes it */
var GO=D.go,END=D.end,jobs=D.jobs;
function slot(i){                                                  /* three rooms a floor; the last two sit in the middle */
 var row=i<9?Math.floor(i/3):3,col=i<9?i%3-1:i-9.5;
 return {x:BX+col*PX,y:BASE+row*PY,z:0}
}
var lifts=jobs.map(function(j,i){return {t0:j.e,t1:j.l,from:j.ask?REAR:{x:OUT,y:RAIL,z:0},to:slot(i),h:RH,i:i}});
var ROOF={x:BX,y:BASE+4*PY-0.03,z:0};
lifts.push({t0:D.beam[0],t1:D.beam[1],from:{x:OUT,y:0.1,z:1.2},to:ROOF,h:0.2,i:-1});
lifts.sort(function(a,b){return a.t0-b.t0});
/* Where a room is on the line, and how far each gate has got with it. The first job stops at every gate, the rest run through. */
function along(j,t){
 if(!j.k){var u=(t-j.s)/(j.e-j.s);return lerp(IN,OUT,clamp(0.72*u+0.28*ease(u)))}
 var x=IN,from=j.s;
 for(var i=0;i<4;i++){
  x=lerp(x,GATE[i],ease((t-from)/(j.k[2*i]-from)));
  if(t<j.k[2*i+1])return x;
  from=j.k[2*i+1]
 }
 return lerp(x,OUT,ease((t-from)/(j.e-from)))
}
function done(j,k,t,x){return j.k?clamp((t-j.k[2*k])/(j.k[2*k+1]-j.k[2*k])):t<j.s?0:t>=j.e?1:clamp((x-GATE[k]+0.7)/1.4)}

/* ---------- light ---------- */
var fill=new T.HemisphereLight(0xcbe5ff,0x5b6478,0.7),key=new T.DirectionalLight(0xffffff,0.8),rim=new T.DirectionalLight(0xffffff,0.25);
key.position.set(-7,12,9);key.target.position.set(1,0,0.5);rim.position.set(6,4,-8);
key.castShadow=true;key.shadow.mapSize.set(2048,2048);key.shadow.bias=-0.0008;key.shadow.normalBias=0.02;
(function(c){c.left=-14;c.right=14;c.top=10;c.bottom=-9;c.near=1;c.far=40})(key.shadow.camera);
S.add(fill,key,key.target,rim);
var weld=new T.PointLight(0xffb45a,0,5.2),lamp=new T.PointLight(0xffc36c,0,7);
weld.position.set(GATE[1],1.5,1.1);S.add(weld,lamp);

/* ---------- the ground: a slab on the drawing table ---------- */
var X1=-10.9,X2=12.9,Z1=-3.1,Z2=4.35;
(function(){
 var w=X2-X1,d=Z2-Z1,c=document.createElement("canvas"),k=80,x=c.getContext("2d");
 c.width=w*k;c.height=d*k;x.scale(k,k);x.translate(-X1,-Z1);
 x.fillStyle="#959b9b";x.fillRect(X1,Z1,w,d);
 for(var i=0;i<900;i++){x.fillStyle=i%2?"rgba(20,30,40,.035)":"rgba(255,255,255,.05)";x.fillRect(X1+rnd(i)*w,Z1+rnd(i+0.5)*d,0.1+rnd(i+0.2)*0.8,0.03+rnd(i+0.7)*0.1)}
 x.fillStyle="rgba(24,36,50,.2)";
 for(i=Math.ceil(X1/2.7);i*2.7<X2;i++)x.fillRect(i*2.7-1.35,Z1,0.03,d);
 x.fillRect(X1,1.72,w,0.03);x.fillRect(X1,-1.72,w,0.03);
 x.fillStyle="#f2b21c";x.fillRect(X1,1.62,OUT-X1+1.1,0.07);x.fillRect(X1,-1.69,OUT-X1+1.1,0.07);
 x.strokeStyle="#f2b21c";x.lineWidth=0.08;x.setLineDash([0.34,0.22]);x.strokeRect(BX-2.55,-1.45,5.1,2.9);x.setLineDash([]);
 for(i=0;i<w/0.5;i++){                                             /* the edge of the site */
  x.fillStyle=i%2?"#fbb401":"#15191c";x.beginPath();
  x.moveTo(X1+i*0.5,Z2);x.lineTo(X1+i*0.5+0.5,Z2);x.lineTo(X1+i*0.5+0.75,Z2-0.24);x.lineTo(X1+i*0.5+0.25,Z2-0.24);x.fill()
 }
 var m=new T.Mesh(plane,new T.MeshLambertMaterial({map:new T.CanvasTexture(c)}));
 m.material.map.anisotropy=8;m.rotation.x=-PI/2;m.position.set((X1+X2)/2,0,(Z1+Z2)/2);m.scale.set(w,d,1);m.receiveShadow=true;S.add(m);
 var b=batch();b.box(0x6f7c88,(X1+X2)/2,-0.09,(Z1+Z2)/2,w,0.16,d).box(0x33455a,(X1+X2)/2,-0.42,(Z1+Z2)/2,w-0.12,0.52,d-0.12);b.finish().castShadow=false
})();

/* ---------- the line: rollers, four gates, the siding ---------- */
(function(){
 var b=batch(),y=batch(null,bright),i,x;
 for(x=IN+0.1;x<OUT+0.75;x+=0.27)b.bar(0x8494a5,x,0.23,-0.86,x,0.23,0.86,0.2,true);
 [-1,1].forEach(function(z){
  b.box(0x26323f,(IN+OUT)/2+0.4,0.2,z*0.96,OUT-IN+1,0.26,0.13);y.box(amber,(IN+OUT)/2+0.4,0.335,z*0.96,OUT-IN+1,0.035,0.14);
  for(x=IN+0.3;x<OUT+0.8;x+=1.35)b.box(0x26323f,x,0.05,z*0.96,0.14,0.1,0.26)
 });
 GATE.forEach(function(gx,k){
  [-1,1].forEach(function(z){
   b.box(0x39485a,gx,0.07,z*1.3,0.62,0.14,0.44);y.box(amber,gx,1.2,z*1.3,0.23,2.2,0.23);
   for(i=0;i<4;i++)b.box(ink,gx,0.32+0.24*i,z*1.3,0.236,0.11,0.236);
   y.bar(ochre,gx,1.75,z*1.22,gx,2.2,z*0.78,0.09)
  });
  y.box(amber,gx,2.33,0,0.3,0.24,2.84).box(ochre,gx,2.2,0,0.2,0.06,2.6);
  for(i=-4;i<=4;i++)b.box(ink,gx-0.152,2.33,i*0.31,0.01,0.245,0.13)
 });
 /* the siding, where a call of yours waits */
 [-1,1].forEach(function(z){b.box(0x26323f,(X1+REAR.x+0.9)/2,0.05,PAD.z+z*0.55,REAR.x+0.9-X1,0.1,0.1)});
 for(x=X1+0.35;x<REAR.x+0.9;x+=0.62)b.box(0x4c5a68,x,0.02,PAD.z,0.16,0.05,1.5);
 [-1,1].forEach(function(z){b.box(amber,REAR.x+0.95,0.2,PAD.z+z*0.55,0.12,0.36,0.22)});
 b.drum(0x26323f,PAD.x,0.05,PAD.z,1.24,0.1).drum(0x566779,PAD.x,0.11,PAD.z,1.08,0.05);
 /* the building's own slab */
 b.box(0x39485a,BX,0.08,0,4.7,0.16,2.35).box(0xe3e9ec,BX,0.19,0,4.5,0.08,2.15);
 b.finish();y.finish()
})();
var rooms=[],holes=[];
var ring=new T.Mesh(new T.RingGeometry(1.0,1.2,40),new T.MeshBasicMaterial({color:amber,transparent:true,depthWrite:false}));
ring.rotation.x=-PI/2;ring.position.set(PAD.x,0.142,PAD.z);S.add(ring);
var padGlow=pool(PAD.x,PAD.z,5,5,0xffb52e);
var gates=GATE.map(function(gx,k){
 var b=batch(null,unlit(0x33404c)),m;b.box(0xffffff,gx,2.33,1.47,0.2,0.2,0.1).box(0xffffff,gx-0.16,2.33,1.36,0.03,0.17,0.17);m=b.finish(true);
 return {lamp:m.material,glow:flare(null,gx-0.1,2.33,1.6,1.1,0xffffff),floor:pool(gx,1.1,3.6,3.4,D.gates[k].light),light:new T.Color(D.gates[k].light)}
});

/* 1, plan: a curtain of blue light. 3, inspect: two rings, green for the fresh agents, blue for the rival. */
var curtain=new T.Mesh(plane,new T.MeshBasicMaterial({color:0x58b9ff,transparent:true,opacity:0,side:T.DoubleSide,depthWrite:false,blending:T.AdditiveBlending}));
curtain.rotation.y=PI/2;curtain.scale.set(2.3,1.9,1);S.add(curtain);
var fresh=band(0x7dffa0,1),rival=band(0x7cc4ff,1),freshWash=band(0x7dffa0,1),rivalWash=band(0x7cc4ff,1);freshWash.scale.y=rivalWash.scale.y=5;
/* 2, build: two arms that weld, and what flies off */
var arms=[1,-1].map(function(side){
 var b=batch();b.drum(0x39485a,GATE[1]+0.95*side,0.09,1.72*side,0.32,0.18).drum(0xd9e0e4,GATE[1]+0.95*side,0.3,1.72*side,0.2,0.3);b.finish();
 return {x:GATE[1]+0.95*side,z:1.72*side,side:side,a:solid(0xf4f6f5),b:solid(0xfbb401),j:solid(0x26323f),tip:solid(0x26323f),hot:flare(null,0,0,0,1.25,0xffd48a)}
});
var sparks=[];for(var q=0;q<26;q++)sparks.push(flare(null,0,0,0,0.2,q%3?0xffc55c:0xfff3cf));
/* 4, merge: the press */
var press=group(GATE[3],1.86,0),tick=null;
(function(){var b=batch(press);b.box(0x26323f,0,0,0,1.02,0.2,1.42).box(amber,0,0.02,0,1.06,0.08,1.46).box(0x8494a5,0,0.32,0,0.16,0.5,0.16);b.finish()})();

/* the two inspectors at their gate: small, but people */
var crew=[[-0.62,0x2fb36a],[0.66,0x2f7de0]].map(function(p){
 var m=group(GATE[2]+p[0],0,2.0),b=batch(m);m.scale.setScalar(1.22);
 b.box(ink,-0.07,0.2,0,0.1,0.4,0.17).box(ink,0.07,0.2,0,0.1,0.4,0.17).box(amber,0,0.55,0,0.32,0.34,0.22).box(0xe9f3da,0,0.52,0,0.33,0.07,0.23)
  .box(0x9a6a48,0,0.81,0,0.18,0.18,0.18).drum(p[1],0,0.94,0,0.15,0.13).box(p[1],0,0.88,-0.05,0.3,0.035,0.36).box(0xf6f6ee,0.02,0.58,-0.2,0.24,0.3,0.03);
 b.finish();return m
});

/* ---------- the crane ---------- */
var MX=BX+3.55,lift3=K.crane(MX,-2.35,6.7,8.9),hook=lift3.hook,cranePaint=lift3.paint,cab=lift3.cab,rope=lift3.rope,red=lift3.red;
var here={x:0,y:0,z:0,swing:0};
function crane(t){
 var prev=null,next=null,i,L;
 for(i=0;i<lifts.length;i++){
  L=lifts[i];
  if(t>=L.t0&&t<L.t1){carry(L.from,L.to,L.h,Math.max(L.to.y,L.from.y)+1.05,(t-L.t0)/(L.t1-L.t0),here);hook(here.x,here.y+L.h,here.z,here.swing);return L}
  if(L.t1<=t)prev=L;else if(!next)next=L
 }
 var from=prev?prev.to:{x:OUT,y:3.1,z:0},fh=prev?prev.h:0,to=next?next.from:{x:MX+2.6,y:5.2,z:1.4},th=next?next.h:0;
 var a={x:from.x,y:from.y+fh,z:from.z},b={x:to.x,y:to.y+th,z:to.z},start=prev?prev.t1:-9,gap=next?next.t0-start:1.4,run=next?Math.min(gap,gap<1?gap:0.9):1.9;
 if(!prev&&next){b.y+=2.2*(1-ramp(t,next.t0-0.5,0.5));hook(b.x,b.y,b.z,0);return null}
 if(next&&gap>1.1){                                                /* time to spare: wait above the next one */
  var hold={x:b.x,y:b.y+1.9,z:b.z};
  if(t<next.t0-0.45)carry(a,hold,0,Math.max(a.y,hold.y)+0.5,(t-start)/Math.min(1,gap-0.5),here);
  else{here.x=b.x;here.z=b.z;here.swing=0;here.y=lerp(hold.y,b.y,ramp(t,next.t0-0.45,0.45))}
 }else carry(a,b,0,Math.max(a.y,b.y)+0.75,(t-start)/run,here);
 hook(here.x,here.y,here.z,here.swing*0.6);return null
}

/* ---------- the last beam: a fir on it, then the flag ---------- */
var last=group(0,0,0);
(function(){
 var b=batch(last);b.box(0xf3f5f2,0,0.03,0,3.1,0.06,0.3).box(0xe3e8e8,0,0.1,0,3.1,0.12,0.09).box(0xf3f5f2,0,0.18,0,3.1,0.06,0.3);
 for(var i=-1;i<=1;i+=2)b.box(amber,i*1.35,0.1,0,0.2,0.2,0.31);
 b.drum(0x6b4a2f,-0.72,0.32,0,0.05,0.26).drum(0x1f7a48,-0.72,0.6,0,0.36,0.44,cone).drum(0x259155,-0.72,0.86,0,0.28,0.4,cone).drum(0x2fa866,-0.72,1.1,0,0.19,0.36,cone);b.finish()
})();
var star=flare(last,-0.72,1.32,0.05,0.5,0xffe08a),fly=K.flag(last,0.55,0.2,0);

/* ---------- the sky behind the slab ---------- */
var DAY=[0x4f93bd,0xa9d3e2],DUSK=[0x3a3a77,0xee9670],NIGHT=[0x050d22,0x1c3a6e];
var view={x:0,y:0,z:0,w:16,psi:0.55,tilt:0.46};
function backdrop(t,n,warm){
 var pick=function(i){return mix(mix(DAY[i],NIGHT[i],n),DUSK[i],0.82*warm)},gr=g.createLinearGradient(0,0,0,H),k=W/view.w;
 gr.addColorStop(0,css(pick(0)));gr.addColorStop(1,css(pick(1)));g.globalAlpha=1;g.fillStyle=gr;g.fillRect(0,0,W,H);
 var ox=-view.x*k*0.35,oy=view.y*k*0.2,i,s=k*1.1;
 if(n>0.05)for(i=0;i<60;i++){
  var x=((rnd(i)*1.3*W+ox*0.4)%W+W)%W,y=rnd(i+0.31)*H*0.75,r=0.5+rnd(i+0.77)*0.8;
  g.globalAlpha=n*(0.35+0.5*rnd(i+0.9)+0.15*Math.sin(t*2+i));g.fillStyle="#fff6e3";g.fillRect(x,y,r*1.5,r*1.5)
 }
 g.globalAlpha=0.09+0.05*n;g.strokeStyle="#dff1ff";g.lineWidth=1;g.beginPath();   /* the drawing table's grid */
 for(x=((ox%s)+s)%s;x<W;x+=s){g.moveTo(Math.round(x)+0.5,0);g.lineTo(Math.round(x)+0.5,H)}
 for(y=((oy%s)+s)%s;y<H;y+=s){g.moveTo(0,Math.round(y)+0.5);g.lineTo(W,Math.round(y)+0.5)}
 g.stroke();g.globalAlpha=1
}

/* ---------- the camera: close on the first job, back for the run, up at the end ---------- */
function camera(t){
 var k=phone?D.cam.phone:D.cam.wide,i=0;
 while(i<k.length-1&&t>=k[i+1][0])i++;
 var a=k[i],b=k[Math.min(i+1,k.length-1)],u=b===a?1:ease((t-a[0])/(b[0]-a[0]));
 function at(k){return k[1]==="job"?along(jobs[0],t-0.06)+0.35:k[1]}
 view.x=lerp(at(a),at(b),u);view.y=lerp(a[2],b[2],u);view.z=lerp(a[3],b[3],u);view.w=lerp(a[4],b[4],u);view.psi=lerp(a[5],b[5],u)
}

/* ---------- the time of day: it runs with the clock ---------- */
function hours(t){
 var k=D.clock,i=0;while(i<k.length-2&&t>=k[i+1][0])i++;
 return lerp(k[i][1],k[i+1][1],clamp((t-k[i][0])/(k[i+1][0]-k[i][0])))
}
var c1=new T.Color(),c2=new T.Color();
function light(t,n,warm){
 fill.color.copy(c1.setHex(0xd4e9ff)).lerp(c2.setHex(0x6f90dd),n);fill.groundColor.setHex(0x6d7280).lerp(c2.setHex(0x26365c),n);fill.intensity=0.72-0.12*n;
 key.color.copy(c1.setHex(0xfff3dd)).lerp(c2.setHex(0xffa563),warm).lerp(c2.setHex(0x8fb0ff),n*0.85);key.intensity=0.74-0.3*n;
 key.position.set(-7+5*warm,12-3*warm,9);
 rim.color.copy(c1.setHex(0x9fd0ff)).lerp(c2.setHex(0xff9d5c),warm);rim.intensity=0.22+0.4*warm;
 cranePaint.emissive.setHex(0xf88700).multiplyScalar(0.02+0.26*n);bright.emissive.setHex(0xf08a00).multiplyScalar(0.02+0.3*n);
 lit.color.setHex(0xffe9b8).lerp(c2.setHex(0xffd27d),n);cab.color.setHex(0x7ba6c0).lerp(c2.setHex(0xffeb9c),n);
 rope.color.setHex(0x1b2a42).lerp(c2.setHex(0xc3d2ea),n);
 plates.forEach(function(m){m.emissiveIntensity=0.06+0.42*n});
 red.opacity=Math.pow(Math.max(0,Math.cos(t*4.4)),6)
}

/* ---------- the line at work ---------- */
var at1={x:0,y:0,z:0,swing:0},power=0;
function work(t,n){
 var busy=[0,0,0,0],i,k,j,p,x,u,lift=crane(t);
 fresh.visible=rival.visible=freshWash.visible=rivalWash.visible=false;
 var weldAt=null,weldU=0,stamp=0;
 for(i=0;i<jobs.length;i++){
  j=jobs[i];p=rooms[i];var S0=slot(i),hole=holes[i];
  var born=i<10?0.55+i*0.07:D.added,seen=over((t-born)/0.34);
  hole.visible=t>=born&&t<j.l-0.1;hole.scale.setScalar(Math.max(0.01,seen));
  hole.material.opacity=(i===10?0.6+0.35*Math.sin(t*9)*(1-ramp(t,D.added+0.9,0.3)):0.55)*(t>=j.e?1-ramp(t,j.l-0.3,0.25):1);
  if(t<j.s||t>=END){p.visible=false;continue}
  p.visible=true;x=along(j,t);
  if(j.ask){                                                       /* a decision has nothing to build: it waits for your answer */
   u=ramp(t,j.s,j.ask-j.s-0.1);p.position.set(lerp(lerp(X1+0.8,PAD.x,u),REAR.x,ramp(t,j.ans+0.28,j.e-j.ans-0.28)),PAD.y,PAD.z);
   var yes=ramp(t,j.ans,0.32);look(p,0.95,yes,t>j.ans+0.26,true);
   p.scale.setScalar(ease((t-j.s)/0.15)*(1+0.04*Math.sin(clamp((t-j.ans)/0.4)*PI)))
  }else{
   p.position.set(x,RAIL,0);p.scale.setScalar(ease((t-j.s)/0.12));
   var w=[done(j,0,t,x),done(j,1,t,x),done(j,2,t,x),done(j,3,t,x)];
   for(k=0;k<4;k++)if(w[k]>0&&w[k]<1){
    busy[k]=Math.max(busy[k],Math.sin(PI*w[k]));
    if(k===1){weldAt=x;weldU=w[1]}
    if(k===2){
     var a=clamp(w[2]*2),b=clamp(w[2]*2-1);
     if(b<=0||!j.k){sweep(fresh,freshWash,x,RAIL+RH*(1-a),Math.sin(PI*a))}
     if(b>0||!j.k){sweep(rival,rivalWash,x,RAIL+RH*(j.k?b:a),Math.sin(PI*(j.k?b:a)))}
    }
    if(k===3)stamp=Math.max(stamp,Math.sin(PI*clamp(w[3]*1.25)))
   }
   look(p,0.42+0.55*w[0],ease(w[1]),w[3]>0.55,false)
  }
  if(t>=j.l){
   u=(t-j.l)/0.3;p.position.set(S0.x,S0.y+0.05*Math.exp(-6*u)*Math.cos(u*9),S0.z);p.scale.setScalar(1);look(p,0,1,true,false)
  }else if(t>=j.e&&lift&&lift.i===i){
   carry(lift.from,lift.to,RH,Math.max(lift.to.y,lift.from.y)+1.05,(t-j.e)/(j.l-j.e),at1);
   p.position.set(at1.x+at1.swing,at1.y,at1.z);p.rotation.z=-at1.swing*0.5
  }
  if(t<j.e||t>=j.l)p.rotation.z=0
 }
 /* the gates' own lamps: off, busy, passed */
 for(k=0;k<4;k++){
  var G=gates[k],on=ramp(t,GO+0.1+k*0.12,0.12),b2=busy[k];
  G.lamp.color.setHex(0x33404c).lerp(c1.setHex(0xffc14a),on*0.75).lerp(c2.copy(G.light),b2);
  G.glow.color.copy(c1.setHex(0xffc14a)).lerp(G.light,b2);G.glow.opacity=on*(0.3+0.7*b2)*(0.45+0.55*n);
  G.floor.opacity=on*(0.1+0.22*n+0.5*b2*(0.4+0.6*n))
 }
 curtain.position.set(GATE[0]-0.75+1.5*pass(t,0),1.2,0);curtain.material.opacity=0.42*busy[0];
 /* arms */
 arms.forEach(function(A,m){
  var act=weldAt===null?0:ramp(weldU,0,0.12)*(1-ramp(weldU,0.88,0.12)),s=t*5.2+m*2;
  var tx=lerp(A.x-0.25*A.side,(weldAt||0)+0.55*Math.sin(s),act),ty=lerp(1.75,RAIL+0.08+RH*weldU,act),tz=lerp(A.z-0.35*A.side,(RD/2+0.1)*A.side,act);
  var sx=A.x,sy=0.45,sz=A.z,dx=tx-sx,dy=ty-sy,dz=tz-sz,d=Math.sqrt(dx*dx+dy*dy+dz*dz),l=0.98,hgt=Math.sqrt(Math.max(0.02,l*l-d*d/4));
  var ex=sx+dx/2+0.2*A.side,ey=sy+dy/2+hgt*0.8,ez=sz+dz/2+hgt*0.55*A.side;
  strut(A.a,sx,sy,sz,ex,ey,ez,0.16);strut(A.b,ex,ey,ez,tx,ty,tz,0.12);
  A.j.position.set(ex,ey,ez);A.j.scale.setScalar(0.22);A.tip.position.set(tx,ty,tz);A.tip.scale.setScalar(0.13);
  A.hot.spot.position.set(tx,ty,tz);A.hot.opacity=act*(0.55+0.45*Math.sin(t*61+m));A.p=[tx,ty,tz,act]
 });
 var hot=arms[0].p[3];weld.intensity=hot*(1.1+0.7*Math.sin(t*47)*Math.sin(t*31));
 sparks.forEach(function(s,m){
  var A=arms[m%2].p,life=(t*2.6+rnd(m))%1,turn=Math.floor(t*2.6+rnd(m)),r1=rnd(m*3.1+turn)-0.5,r2=rnd(m*1.7+turn*2.3);
  s.opacity=A[3]*(1-life*life);s.spot.position.set(A[0]+r1*1.7*life,A[1]+(1.5*r2+0.2)*life-1.9*life*life,A[2]+(m%2?-1:1)*(0.2+r2*0.8)*life);s.spot.scale.setScalar(0.3*(1.05-life))
 });
 press.position.y=1.86-0.5*stamp;
 crew.forEach(function(m,i2){m.position.y=0.05*Math.abs(Math.sin(t*7+i2*1.3))*busy[2];m.rotation.y=-0.25+0.5*i2});
 /* the siding */
 var J=jobs[D.call],wait=ramp(t,J.ask-0.15,0.25)*(1-ramp(t,J.ans+0.35,0.25));
 ring.material.opacity=0.16+wait*(0.62+0.38*Math.sin(t*6.5));ring.scale.setScalar(1+wait*0.05*Math.sin(t*6.5));padGlow.opacity=0.75*wait;
 lamp.intensity=0.9*n;lamp.position.set(BX-1.5,2.4,3.1);
 /* the last beam */
 var B=D.beam;last.visible=t>=B[0]-0.55;
 if(last.visible){
  if(t<B[0])last.position.set(OUT,0.1,1.2);
  else if(t<B[1]&&lift){carry(lift.from,lift.to,0.2,lift.to.y+1.05,(t-B[0])/(B[1]-B[0]),at1);last.position.set(at1.x+at1.swing,at1.y,at1.z);last.rotation.z=-at1.swing*0.4}
  else{last.position.set(ROOF.x,ROOF.y,ROOF.z);last.rotation.z=0}
  last.scale.setScalar(over((t-B[0]+0.55)/0.35));
  var up=t-B[1]-0.1;fly(t,up);star.opacity=0.8*ramp(up,0,0.4)*(0.7+0.3*Math.sin(t*5));
 }
}
function sweep(b,wash,x,y,v){
 b.visible=wash.visible=v>0.02;b.position.set(x,y,0);wash.position.set(x,y-0.02,0);b.material.opacity=v;wash.material.opacity=0.42*v
}
function pass(t,k){for(var i=0;i<jobs.length;i++){var j=jobs[i];if(j.ask||t<j.s||t>=j.e)continue;var u=done(j,k,t,along(j,t));if(u>0&&u<1)return u}return 0}

/* ---------- words over the picture ---------- */
function tagEl(cls,html){var n=document.createElement("span");n.className="ln-l "+cls;n.innerHTML=html;box.appendChild(n);return n}
var names=GATE.map(function(_x,k){return tagEl("ln-g",'<i></i>'+D.gates[k].name)}),chip=tagEl("ln-j",""),call=tagEl("ln-j ln-y",D.callLabel),plus=tagEl("ln-j ln-b",D.addedLabel),stampEl=tagEl("ln-out",D.stamp);
var spot=vec(0,0,0);
function put(node,x,y,z,o,s,free){
 node.style.opacity=o>0.01?String(Math.round(o*100)/100):"0";if(o<=0.01)return;
 spot.set(x,y,z).project(C);var px=(spot.x+1)/2*W,py=(1-spot.y)/2*H;
 if(!free){var half=node.offsetWidth/2+4;px=Math.max(half,Math.min(W-half,px))}
 node.style.transform="translate("+px.toFixed(1)+"px,"+py.toFixed(1)+"px) translate(-50%,-100%) scale("+(s||1)+")"
}
var msgs=root.querySelectorAll(".ln-msgs li"),cells=root.querySelectorAll(".ln-cells i"),goals=root.querySelectorAll(".ln-goal"),count=root.querySelector(".ln-count");
var capT=box.querySelector(".ln-cap b"),capL=box.querySelector(".ln-cap span"),day=box.querySelector(".ln-day"),clk=box.querySelector(".ln-clk"),fillBar=root.querySelector(".ln-bar i"),chat=root.querySelector(".ln-chat");
var shown={};
function set(key,value,fn){if(shown[key]!==value){shown[key]=value;fn(value)}}
function words(t,hr){
 [].forEach.call(msgs,function(li,i){set("m"+i,t>=D.chat[i],function(v){li.classList.toggle("on",v)})});
 var merged=0;
 jobs.forEach(function(j,i){
  var s=t>=j.e-0.12?"ok":j.ask&&t>=j.ask&&t<j.ans?"ask":t>=j.s?"now":i===10&&t<D.added?"no":"";if(s==="ok")merged++;
  set("c"+i,s,function(v){cells[i].className=v})
 });
 set("n",merged+"/"+(t<D.added?10:11),function(){count.textContent=merged+" of "+(t<D.added?10:11)+" done"});
 set("who",jobs[D.call].ask<=t&&t<jobs[D.call].ans?"ask":t<GO?"idle":t>=D.beam[1]?"out":"run",function(v){chat.dataset.state=v});
 [].forEach.call(goals,function(el,i){
  var v=D.goals[i].start;D.goals[i].marks.forEach(function(m){if(t>=m[0])v=m[1]});
  set("g"+i,v,function(){
   var G=D.goals[i],f=(v-G.start0)/(G.target-G.start0);
   el.querySelector("b").textContent=G.unit==="s"?v+" s":v+"/"+G.target;el.querySelector("i").style.transform="scaleX("+f.toFixed(3)+")";el.classList.toggle("met",v===G.target)
  })
 });
 var k=0;while(k<D.caps.length-1&&t>=D.caps[k+1][0])k++;
 set("cap",k,function(){
  capT.textContent=D.caps[k][1];capL.textContent=D.caps[k][2];
  var c=capT.parentNode;c.classList.remove("in");void c.offsetWidth;c.classList.add("in")
 });
 var h=Math.floor(hr),m=Math.floor((hr-h)*6);
 set("day",Math.floor(h/24)+1,function(v){day.textContent="Day "+v});
 set("clk",h%24*10+m,function(){clk.textContent=("0"+h%24).slice(-2)+":"+m+"0"});
 fillBar.style.transform="scaleX("+(t/END).toFixed(4)+")";
 /* close up, the caption names the gate. The signs are for the opening and the run; a phone is too small for them */
 var first=ramp(t,D.caps[2][0]-0.25,0.2)*(1-ramp(t,jobs[1].s-0.1,0.4)),signs=phone?0:(1-first)*(1-ramp(t,D.added+0.3,0.3));
 names.forEach(function(nm,i){
  var inUse=pass(t,i)>0;
  put(nm,GATE[i],2.62,0,signs*ramp(t,GO+0.1+i*0.12,0.2),view.w<12?1:0.86,true);set("nm"+i,inUse,function(v){nm.classList.toggle("on",v)})
 });
 var A=jobs[0],o=ramp(t,A.s+0.5,0.2)*(1-ramp(t,A.l+0.5,0.25)),pr=rooms[0].position,okd=t>=A.k[7]-0.15;
 set("chip",okd,function(v){chip.innerHTML=v?D.merged:D.first;chip.classList.toggle("ln-ok",v)});
 put(chip,pr.x-0.1,pr.y+(t<A.e?-0.3:1.75),pr.z+(t<A.e?1.45:0),o,1,false);if(t<A.e&&o>0.01)chip.style.transform=chip.style.transform.replace("-100%","0%");
 var J=jobs[D.call];put(call,PAD.x,PAD.y+1.35,PAD.z,ramp(t,J.ask-0.05,0.2)*(1-ramp(t,J.ans+0.2,0.2)),1);
 var P=slot(10);put(plus,P.x+0.3,P.y+1.25,0,ramp(t,D.added,0.15)*(1-ramp(t,jobs[10].e+0.1,0.25)),over((t-D.added)/0.3));
 var so=t-D.beam[1]-0.45;stampEl.style.opacity=so>0?"1":"0";stampEl.style.transform="rotate(-5deg) scale("+(so>0?lerp(1.6,1,ease(so/0.16)).toFixed(3):1)+")"
}

function at(t){
 if(!W||!H)return;
 var hr=hours(t),h=hr%24,sun=clamp((Math.cos((h-13)/24*TAU)+0.3)/0.66),n=1-ease(sun),warm=clamp(4*sun*(1-sun))*0.9;
 camera(t);aim(C,view,W,H);backdrop(t,n,warm);light(t,n,warm);work(t,n);words(t,hr);R.render(S,C);
 box.style.setProperty("--fade",String(Math.max(1-ramp(t,0,0.3),ramp(t,END-0.4,0.4)).toFixed(3)))
}

/* ---------- play ---------- */
var still=window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)"),button=root.querySelector(".ln-play");
var time=0,last0=0,frame=0,visible=!window.IntersectionObserver,playing=true,fixed=false;
var late=0,plain=false;                                            /* a computer that can't keep up gets fewer pixels and no shadows */
function step(now){
 frame=0;
 if(last0){
  var dt=(now-last0)/1000;time=(time+Math.min(0.1,dt))%END;late=dt>0.042?late+1:Math.max(0,late-2);
  if(late>40&&!plain){plain=true;key.castShadow=false;size()}
 }
 last0=now;at(time);frame=requestAnimationFrame(step)
}
function play(){
 var run=playing&&visible&&!document.hidden&&!fixed;
 if(run){if(!frame){last0=0;frame=requestAnimationFrame(step)}}
 else{cancelAnimationFrame(frame);frame=0;last0=0;if(visible&&W)at(time)}
 button.textContent=playing?"Pause":"Play";button.setAttribute("aria-label",button.textContent+" the Superintendent animation")
}
function settle(){playing=!(still&&still.matches);time=playing?0:END-1;play()}
function size(){
 W=box.clientWidth;H=box.clientHeight;if(!W||!H)return;phone=W<480;
 var dp=Math.min(2,window.devicePixelRatio||1);R.setPixelRatio(plain?1:Math.max(1.5,dp));R.setSize(W,H,false);
 sky.width=Math.round(W*dp);sky.height=Math.round(H*dp);g.setTransform(dp,0,0,dp,0,0);if(visible)at(time)
}
function begin(){
 jobs.forEach(function(j,i){rooms.push(room(j.n));var s=slot(i),q=group(s.x,s.y,s.z),m=wires(q,0x8fdcff,RW,RH,RD);q.material=m.material;holes.push(q)});
 root.classList.add("ln-live");button.hidden=false;
 button.onclick=function(){playing=!playing;play()};
 box.lineAt=function(t){fixed=true;cancelAnimationFrame(frame);frame=0;time=t;if(plain){plain=false;key.castShadow=true;size()}at(t)};   /* one moment, always at full quality */
 size();settle();at(time);
 if(still&&still.addEventListener)still.addEventListener("change",settle);
 document.addEventListener("visibilitychange",play);
 if(window.IntersectionObserver)new IntersectionObserver(function(es){visible=es[es.length-1].isIntersecting;play()},{rootMargin:"40px"}).observe(box);
 if(window.ResizeObserver)new ResizeObserver(size).observe(box);else window.addEventListener("resize",size)
}
lettered(begin)
})();
/* Four windows in the site fence ("Why Topping Out") and what you see through them: a night's work, an inspection, a builder
   whose model is swapped, and the site diary. Each is a small scene of its own, built from kit.js. One renderer draws them all,
   and each picture is copied into its window. As in the film, what you see follows from the time alone. */
(function(){
"use strict";
var fence=document.getElementById("hoard"),T=window.THREE,PI=Math.PI,TAU=PI*2,ink=0x101316,amber=0xFBB401;
if(!fence||!T||!window.IntersectionObserver)return;
var WORDS=[["merged"],["Fresh agents look first","Then a rival model","It finds one","Fixed","Greptile and the tests","Pass. Merged"],["Frontier","Fast","Cheap","Same wall, as drawn","Model: "],["Job # files what it learned","Job # reads that first","Then it starts","JOB","Decision","Lesson","Proof"]];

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
})();
