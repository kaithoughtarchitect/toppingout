(function(){var m=document.getElementById("memmap");if(!m)return;m.classList.add("js");
var svg=m.querySelector("svg"),sc=m.querySelector(".cutsc"),nodes=[].slice.call(m.querySelectorAll(".nd")),cards=[].slice.call(m.querySelectorAll(".mem:not(.tour)")),links=[].slice.call(m.querySelectorAll(".lk[id]")),
 order=cards.map(function(c){return c.dataset.m}),tour=m.querySelector(".tour"),tb=m.querySelector("[data-tour]"),tt=svg.getElementById("tt"),
 TOUR=[["job", null, 1, "J12 learns something", "Mid-job, the foreman finds a lesson worth keeping: a trap in this repo, a method that worked, a decision and the reason for it."], ["logbook", "p-card", 1, "/f-card makes it a card", "It picks a type, checks the Logbook for a twin, scores the card and shows it to you. With your yes it is filed: the card, its row in the index, its links."], ["logbook", null, 1, "It links to what it builds on", "The index gets a row for the new card, and logbook_links.md records that it refines an older one. Well-linked cards are the ones that stay live when the Logbook is thinned."], ["logbook", "p-load", 1, "J13 starts knowing it", "A fresh session remembers nothing. Before any work, /f-shift searches the Logbook for the job's area, lists the cards in force and checks what each one says against the repo as it is now: holds, or stale. A stale card stays listed, but the job follows the repo, and /f-dream proposes the update."], ["logbook", "p-load", 3, "It keeps coming back", "J14 and J15 load the same card. A lesson that keeps coming back is a rule waiting to be written."], ["rules", "p-distill", 1, "/f-distill pours a rule", "It proposes a firm rule and shows it to you first. With your OK it goes into the repo's own instructions or RULES.md, for good."], ["archive", "p-arch", 1, "Old cards go down to the archive", "Past 250 live cards, /f-shift has /f-archive move older ones to the archive and leave 50 index cards. /f-archive-search still finds them."]],still=!!(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches),cur="logbook",ts=-1,tt0=0,raf=0,seen=true;
function light(k,path){nodes.forEach(function(n){var on=n.dataset.n===k;n.classList.toggle("on",on);n.setAttribute("aria-pressed",on?"true":"false")});
 links.forEach(function(l){l.classList.toggle("hot",path?l.id===path:l.classList.contains("lk-"+k))});svg.classList.add("picked");seek(k)}
/* on a narrow screen the drawing scrolls sideways: bring the lit part into view */
function seek(k){if(sc.scrollWidth<=sc.clientWidth+1)return;var n=nodes.filter(function(x){return x.dataset.n===k})[0];if(!n)return;var r=n.getBoundingClientRect(),S=sc.getBoundingClientRect();
 if(r.left>=S.left+8&&r.right<=S.right-8)return;var x=Math.max(0,sc.scrollLeft+r.left+r.width/2-S.left-S.width/2);if(sc.scrollTo&&!still)sc.scrollTo({left:x,behavior:"smooth"});else sc.scrollLeft=x}
function pick(k){stop();cur=k;light(k);cards.forEach(function(c){c.hidden=c.dataset.m!==k});tour.hidden=true}
function go(d){var i=order.indexOf(cur);pick(order[(i+d+order.length)%order.length])}
nodes.forEach(function(n){n.addEventListener("click",function(){pick(n.dataset.n)});n.addEventListener("keydown",function(e){if(e.key==="Enter"||e.key===" "){e.preventDefault();pick(n.dataset.n)}})});
[].forEach.call(m.querySelectorAll("[data-go]"),function(b){b.addEventListener("click",function(){go(+b.dataset.go)})});
/* the tour: one lesson, from the job that learned it to the foundations and the archive. Each step holds long enough to read its text */
var STEP=4200;
function show(i){ts=i;tt0=performance.now();var s=TOUR[i];STEP=Math.max(4200,1200+38*(s[3].length+s[4].length));light(s[0],s[1]);cards.forEach(function(c){c.hidden=true});tour.hidden=false;
 tour.querySelector(".tn").textContent="Step "+(i+1)+" of "+TOUR.length;tour.querySelector("h3").textContent=s[3];tour.querySelector("p").textContent=s[4];
 tour.querySelector("[data-next]").textContent=i===TOUR.length-1?"Done":"Next →";
 if(still||!s[1])place(s[1],1)}
var PARK={job:"220 172",logbook:"496 158"};function place(path,u){if(!path){tt.setAttribute("transform","translate("+(PARK[ts>=0?TOUR[ts][0]:"job"]||PARK.job)+")");return}var p=svg.getElementById(path),L=p.getTotalLength(),pt=p.getPointAtLength(L*u);tt.setAttribute("transform","translate("+pt.x+" "+pt.y+")")}
function frame(now){if(ts<0)return;var s=TOUR[ts],e=now-tt0;
 if(s[1]&&seen){var reps=s[2],per=Math.min(1700,(STEP-400)/reps),k=Math.floor(e/per);place(s[1],k<reps?(e%per)/per:1)}
 if(!still&&seen&&e>STEP){if(ts<TOUR.length-1)show(ts+1);else{stop();pick("logbook");return}}
 raf=requestAnimationFrame(frame)}
function start(){svg.classList.add("touring");tb.textContent="Stop";tb.setAttribute("aria-pressed","true");show(0);cancelAnimationFrame(raf);raf=requestAnimationFrame(frame)}
function stop(){if(ts<0)return;ts=-1;cancelAnimationFrame(raf);svg.classList.remove("touring");tb.textContent="▶ Follow one lesson";tb.setAttribute("aria-pressed","false");tt.setAttribute("transform","translate(-40 -40)")}
tb.addEventListener("click",function(){ts<0?start():(stop(),pick(cur))});
tour.querySelector("[data-next]").addEventListener("click",function(){if(ts<TOUR.length-1)show(ts+1);else{stop();pick("logbook")}});
[].forEach.call(m.querySelectorAll(".mx"),function(x){var d=document.createElement("dialog"),b=x.querySelector(".mxb");d.className="mdlg";d.setAttribute("aria-label",x.dataset.title);d.innerHTML='<div class="mdh"><span></span><button type="button">Close</button></div><div class="mdb"></div>';d.querySelector(".mdh span").textContent=x.dataset.title;d.querySelector(".mdb").appendChild(b);b.classList.remove("mxb");(m.closest(".piece")||document.body).appendChild(d);d.querySelector(".mdh button").addEventListener("click",function(){d.close()});d.addEventListener("click",function(e){if(e.target===d)d.close()});x.querySelector(".mdiag").addEventListener("click",function(){if(d.showModal)d.showModal();else d.setAttribute("open","")})});
cards.forEach(function(c){c.hidden=c.dataset.m!=="logbook"});tour.hidden=true;
if(svg.pauseAnimations){if(still)svg.pauseAnimations();else if(window.IntersectionObserver)new IntersectionObserver(function(es){seen=es[0].isIntersecting;seen?svg.unpauseAnimations():svg.pauseAnimations();if(seen&&ts>=0)tt0=performance.now()}).observe(svg)}
})();
(function(){var m=document.getElementById("memmap");if(!m)return;var box=m.querySelector(".mems"),sc=m.querySelector(".cutsc"),svg=sc.querySelector("svg"),
 ar=document.createElement("i"),nav=box.querySelector(".mems>.mnav"),sh=document.createElement("button"),wide=matchMedia("(min-width:1200px)");
ar.className="marrow";ar.setAttribute("aria-hidden","true");m.appendChild(ar);sh.type="button";sh.className="mshut";sh.textContent="Hide";nav.appendChild(sh);
sh.addEventListener("click",function(){m.classList.add("shut")});
function pin(){if(!wide.matches){box.style.cssText="";return}var n=svg.querySelector(".nd.on");if(!n)return;
 var M=m.getBoundingClientRect(),S=sc.getBoundingClientRect(),r=n.getBoundingClientRect(),G=14,A=11,W=box.offsetWidth;
 box.style.maxHeight=(S.height-16)+"px";var H=box.offsetHeight,x=r.right-M.left+G+A,side="r";
 if(x+W>S.right-M.left-8){x=r.left-M.left-G-A-W;side="l"}if(x<S.left-M.left+8){x=S.left-M.left+8;side=""}
 var cy=r.top+r.height/2-M.top,y=Math.max(S.top-M.top+8,Math.min(S.bottom-M.top-H-8,cy-H/2));
 /* during the tour the card docks in the corner that hides least of the lit part and the path the lesson is travelling */
 if(svg.classList.contains("touring")){var hot=svg.querySelector(".lk.hot"),av=hot?[r,hot.getBoundingClientRect()]:[r],x0=S.left-M.left+8,x1=S.right-M.left-W-8,y0=S.top-M.top+8,y1=S.bottom-M.top-H-8,best=null;
  [[x0,y1],[x0,y0],[x1,y1],[x1,y0]].forEach(function(c){var o=0;av.forEach(function(a){var w=Math.min(c[0]+W,a.right-M.left)-Math.max(c[0],a.left-M.left),h=Math.min(c[1]+H,a.bottom-M.top)-Math.max(c[1],a.top-M.top);if(w>0&&h>0)o+=w*h});if(!best||o<best[2])best=[c[0],c[1],o]});
  x=best[0];y=best[1];side=""}
 box.style.left=x+"px";box.style.top=y+"px";ar.className="marrow "+side;ar.style.opacity=side?1:0;
 ar.style.top=Math.max(y+12,Math.min(y+H-34,cy-A))+"px";ar.style.left=(side==="r"?x-2*A:x+W)+"px"}
/* the card follows whichever part is lit: a tap, Previous and Next, or the tour */
new MutationObserver(function(){m.classList.remove("shut");requestAnimationFrame(pin)}).observe(svg,{subtree:true,attributes:true,attributeFilter:["class"]});
addEventListener("resize",pin);addEventListener("load",pin);if(document.fonts&&document.fonts.ready)document.fonts.ready.then(pin);if(!svg.querySelector(".nd.on"))m.classList.add("shut");pin()})()
