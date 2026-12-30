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
