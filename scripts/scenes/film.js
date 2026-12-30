/* The bot runs a board. One line in 3D: a job is a room that passes four gates and goes up on the building, beside the
   chat that steers it. Everything on screen follows from the time alone, so pausing, the still picture and the tests all
   call the same at(t). Built from kit.js; its words and times come from scripts/docs_scenes.py. */
(function(){
"use strict";
var root=document.getElementById("oj"),box=document.getElementById("ln-box");
if(!root||!box)return;
var D=__FILM__,T=window.THREE,PI=Math.PI,TAU=PI*2,R;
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
