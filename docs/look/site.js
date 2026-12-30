/* the site hoist: on every sheet whose plan entry lists its sections, a cage rides the mast to the one you are on.
   Sections that are tabs follow the open tab; sections down the page follow the scroll. */
(function(){var ul=document.querySelector("nav.plan .subs");if(!ul)return;
var links=[].slice.call(ul.querySelectorAll("a[href^='#']")),tg=links.map(function(a){return document.getElementById(decodeURIComponent(a.getAttribute("href").slice(1)))});
if(links.length<2||tg.indexOf(null)>=0)return;ul.classList.add("hoisted");
var m=document.createElement("span"),c=document.createElement("span"),w=document.createElement("span");m.className="hmast";c.className="hcage";w.className="hcw";
[m,w,c].forEach(function(e){e.setAttribute("aria-hidden","true");ul.appendChild(e)});c.innerHTML='<svg viewBox="0 0 16 19"><circle class="lamp" cx="8" cy="1.8" r="1.6" stroke="#101316" stroke-width=".8"/><rect x=".75" y="3.5" width="14.5" height="14.75" fill="#FBB401" stroke="#101316" stroke-width="1.5"/><rect x="3" y="6" width="10" height="9.5" fill="#E8EDF0" stroke="#101316" stroke-width=".8"/><path d="M5.5 6v9.5M8 6v9.5M10.5 6v9.5M3 8.4h10M3 10.8h10M3 13.2h10" stroke="#101316" stroke-width=".5" opacity=".55"/></svg>';
var tabs=tg.every(function(t){return t.getAttribute("role")==="tab"}),cur=-1,raf=0;
function place(){var a=links[cur];if(!a)return;var y=a.offsetTop+(a.offsetHeight-19)/2,H=ul.clientHeight;
 c.style.transform="translateY("+y+"px)";w.style.transform="translateY("+Math.max(2,H-y-30)+"px)"}
function which(){var k=0;if(tabs){tg.forEach(function(t,i){if(t.getAttribute("aria-selected")==="true")k=i});return k}
 var line=innerHeight*.35;tg.forEach(function(t,i){if(t.getBoundingClientRect().top<=line)k=i});
 if(innerHeight+scrollY>=document.documentElement.scrollHeight-4)k=tg.length-1;return k}
function spy(){raf=0;var k=which();if(k===cur)return;var first=cur<0;if(links[cur])links[cur].classList.remove("here");cur=k;links[k].classList.add("here");
 if(first){c.style.transition=w.style.transition="none";place();void c.offsetWidth;c.style.transition=w.style.transition="";return}
 c.classList.add("moving");place()}
c.addEventListener("transitionend",function(){c.classList.remove("moving")});
function soon(){if(!raf)raf=requestAnimationFrame(spy)}
if(tabs){var mo=new MutationObserver(soon);tg.forEach(function(t){mo.observe(t,{attributes:true,attributeFilter:["aria-selected"]})})}
else addEventListener("scroll",soon,{passive:true});
links.forEach(function(a){a.addEventListener("click",function(){setTimeout(soon,60)})});
addEventListener("resize",function(){place()});c.style.opacity=w.style.opacity="0";
setTimeout(function(){spy();c.style.opacity=w.style.opacity=""},0)})();
(function(){
/* the phone menu lies over the page: what it covers can't be reached until it closes, and then you are back where you were */
var site=document.querySelector(".site"),plan=document.querySelector(".plan"),btns=[].slice.call(document.querySelectorAll("[data-plan]")),from=null;
function menu(o){if(!site||!plan||site.classList.contains("open")===o)return;site.classList.toggle("open",o);
 btns.forEach(function(x){x.setAttribute("aria-expanded",o?"true":"false")});[].forEach.call(site.children,function(x){if(x!==plan)x.inert=o});
 if(o){from=document.activeElement;var x=plan.querySelector("[data-plan]");if(x)x.focus()}else if(from){from.focus();from=null}}
btns.forEach(function(b){b.addEventListener("click",function(){menu(!site.classList.contains("open"))})});
document.querySelectorAll(".plan a").forEach(function(a){a.addEventListener("click",function(){menu(false)})});
document.addEventListener("keydown",function(e){if(e.key==="Escape")menu(false)});document.addEventListener("menu-close",function(){menu(false)});
addEventListener("resize",function(){if(innerWidth>900)menu(false)});
var root=function(u){return u.split("/").slice(0,3).join("/")};
document.querySelectorAll("[data-back]").forEach(function(a){a.addEventListener("click",function(e){var r=document.referrer;if(r&&root(r)===root(location.href)&&history.length>1){e.preventDefault();history.back()}})});
function sync(f){try{var d=f.contentDocument;if(!d||!d.documentElement)return;var t=document.documentElement.getAttribute("data-theme");if(t)d.documentElement.setAttribute("data-theme",t);else d.documentElement.removeAttribute("data-theme");if(!d.getElementById("site-frame")){var s=d.createElement("style");s.id="site-frame";s.textContent="[data-theme-toggle],.theme-toggle{display:none!important}"+(/atlas/.test(f.getAttribute("src"))?"header .kick{display:none!important}":"");(d.head||d.documentElement).appendChild(s)}}catch(e){}}
var frames=[].slice.call(document.querySelectorAll("iframe.frame"));
frames.forEach(function(f){f.addEventListener("load",function(){sync(f)});sync(f)});
new MutationObserver(function(){frames.forEach(sync)}).observe(document.documentElement,{attributes:true,attributeFilter:["data-theme"]});
var tabs=[].slice.call(document.querySelectorAll("[data-tab]"));
if(tabs.length){var fr=frames[0];var pick=function(k){tabs.forEach(function(t){var on=t.getAttribute("data-tab")===k;t.setAttribute("aria-selected",on?"true":"false");if(on&&fr.getAttribute("src")!==t.getAttribute("data-src"))fr.setAttribute("src",t.getAttribute("data-src"))})};
 tabs.forEach(function(t){t.addEventListener("click",function(){var k=t.getAttribute("data-tab");pick(k);history.replaceState(null,"","#"+k)})});
 pick(location.hash==="#builder"?"builder":"foreman");window.addEventListener("hashchange",function(){pick(location.hash==="#builder"?"builder":"foreman")})}
})();

(function(){"use strict";
var doc=document,root=doc.documentElement,up=doc.body.getAttribute("data-base")||"",calm=window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches;
function all(q,from){return [].slice.call((from||doc).querySelectorAll(q))}

if(/Mac|iPhone|iPad/.test(navigator.platform))all(".find kbd").forEach(function(k){k.textContent="\u2318 K"});

/* ---- copy ---- */
function copy(t){return navigator.clipboard&&window.isSecureContext?navigator.clipboard.writeText(t).catch(function(){return byhand(t)}):byhand(t)}
function byhand(t){var a=doc.createElement("textarea");a.value=t;a.style.cssText="position:fixed;opacity:0";doc.body.appendChild(a);a.select();var ok=false;try{ok=doc.execCommand("copy")}catch(e){}a.remove();return ok?Promise.resolve():Promise.reject()}
doc.addEventListener("click",function(e){var el=e.target.closest&&e.target.closest("[data-copytext],[data-copypage]");if(!el)return;
 var t=el.hasAttribute("data-copypage")?doc.getElementById("page-md").textContent.replace(/<\\\//g,"</"):el.getAttribute("data-copytext"),was=el.getAttribute("data-was")||el.textContent;el.setAttribute("data-was",was);
 function say(w){el.textContent=w;clearTimeout(el._t);el._t=setTimeout(function(){el.textContent=was},1500)}copy(t).then(function(){say("Copied")},function(){say("Select it and copy")})});

/* ---- the menu opens where you are ---- */
(function(){var p=doc.querySelector(".menu"),c=p&&p.querySelector(".it[aria-current]");if(!c)return;var y=c.getBoundingClientRect().top-p.getBoundingClientRect().top;if(y>p.clientHeight*.6)p.scrollTop=y-p.clientHeight*.3})();

/* ---- the tower: a floor for each lesson you finish, kept in this browser ---- */
var KEY="to-floors",lessons=all(".menu [data-floor]").map(function(e){return e.getAttribute("data-floor")});
function mine(){try{var a=JSON.parse(localStorage.getItem(KEY)||"[]");return lessons.filter(function(p){return a.indexOf(p)>=0})}catch(e){return []}}
function keep(a){try{localStorage.setItem(KEY,JSON.stringify(a))}catch(e){}}
var tower=doc.querySelector(".dside .topout"),panel=doc.getElementById("floor"),here=panel&&panel.getAttribute("data-lesson");
function show(landed){var m=mine(),left=lessons.length-m.length;
 all(".menu [data-floor],.less [data-floor]").forEach(function(e){e.classList.toggle("up",m.indexOf(e.getAttribute("data-floor"))>=0)});
 all(".closer .fl[data-floor]").forEach(function(e){e.classList.toggle("mine",m.indexOf(e.getAttribute("data-floor"))>=0)});
 var front=doc.querySelector(".closer [data-tower-note]");if(front){front._was=front._was||front.textContent;front.textContent=!m.length?front._was:left?m.length+" of "+lessons.length+" floors are yours. Their lights are on.":"All "+lessons.length+" floors are yours. Topped out."}
 if(!tower)return;tower.classList.add("pre");
 all(".fl",tower).forEach(function(f){var p=f.getAttribute("data-floor");f.classList.toggle("on",m.indexOf(p)>=0);f.classList.toggle("here",p===here);f.classList.remove("land");
  if(p===landed){void f.getBoundingClientRect();f.classList.add("land")}});
 setTimeout(function(){tower.classList.toggle("go",mine().length===lessons.length)},landed&&!calm?800:0);
 all("[data-count]").forEach(function(e){e.textContent=m.length+" of "+lessons.length});
 var note=doc.querySelector(".dside [data-tower-note]");if(note){note._was=note._was||note.textContent;note.textContent=left?note._was:"Topped out. Every lesson is done."}
 var on=m.indexOf(here)>=0,n=lessons.indexOf(here)+1,b=panel.querySelector("[data-up]"),s=panel.querySelector("[data-say]");panel.classList.toggle("done",on);
 b.textContent=on?"Take floor "+n+" down":"Put up floor "+n;
 s.textContent=on?(left?"Floor "+n+" is up. "+(left===1?"One more and it tops out.":left+" to go before it tops out."):"Topped out. All eight floors are up, and the last beam is on."):"Finished this lesson? Put its floor up. The crane does the rest."}
if(panel)panel.querySelector("[data-up]").addEventListener("click",function(){var m=mine(),k=m.indexOf(here);if(k>=0)m.splice(k,1);else m.push(here);keep(m);show(k<0?here:"");
 if(k<0&&tower){var r=tower.getBoundingClientRect();if(r.bottom<80||r.top>innerHeight-120)tower.scrollIntoView({block:"center",behavior:calm?"auto":"smooth"})}});
if(lessons.length)show();

/* ---- the numbered steps of a page, ticked off as you go, kept in this browser ---- */
var ticks=null;
(function(){var side=doc.querySelector(".ticks");if(!side)return;var K="to-steps",pid=side.getAttribute("data-page"),boxes=all("input",side);
 function kept(){try{return JSON.parse(localStorage.getItem(K))||{}}catch(e){return {}}}
 function id(x){return x.getAttribute("data-tick")}
 function step(x){return doc.getElementById(id(x)).closest("li")}
 function save(){var a=kept();a[pid]=boxes.filter(function(x){return x.checked}).map(id);try{localStorage.setItem(K,JSON.stringify(a))}catch(e){}done()}
 var own=boxes.map(function(x){var l=doc.createElement("label"),c=doc.createElement("input");l.className="tk";c.type="checkbox";c.setAttribute("aria-label",x.getAttribute("aria-label"));l.appendChild(c);l.appendChild(doc.createTextNode("Done"));
  step(x).appendChild(l);c.addEventListener("change",function(){x.checked=c.checked;save()});return c});
 function done(){var n=0;boxes.forEach(function(x,k){if(x.checked)n++;own[k].checked=x.checked;step(x).classList.toggle("done",x.checked)});side.querySelector("[data-ticked]").textContent=n+" of "+boxes.length}
 ticks=function(){var had=kept()[pid]||[];boxes.forEach(function(x){x.checked=had.indexOf(id(x))>=0});done()};ticks();side.addEventListener("change",save)})();

/* ---- a page the browser brings back with Back, or one open in another tab, shows what was saved since ---- */
function again(){if(lessons.length)show();if(ticks)ticks();var t,b=doc.querySelector("[data-theme-toggle]");try{t=localStorage.getItem("foreman-theme")}catch(e){}
 if(b&&(t==="light"||t==="dark")&&t!==root.getAttribute("data-theme"))b.click()}
addEventListener("pageshow",function(e){if(e.persisted)again()});addEventListener("storage",again);

/* ---- drift, drawn: set the floors one job at a time ---- */
(function(){var f=doc.getElementById("plumb");if(!f)return;var r=f.querySelector("input"),o=f.querySelector("output"),say=f.querySelector(".pctl p"),fl=all(".pf",f),touched=0;
 function set(n){fl.forEach(function(g){g.classList.toggle("off",+g.getAttribute("data-n")>n)});o.textContent=n;r.value=n;
  say.textContent=n<3?"Nobody would notice yet.":n<6?"Now you can see it. Each floor still looks fine from the one below.":"Every floor on the left was only a little off the one below."}
 r.addEventListener("input",function(){touched=1;set(+r.value)});
 if(calm||!window.IntersectionObserver)return;set(1);
 var io=new IntersectionObserver(function(es){if(!es[0].isIntersecting)return;io.disconnect();var n=1;(function next(){if(touched||n>=8)return;set(++n);setTimeout(next,430)})()},{threshold:.55});io.observe(f)})();

/* ---- search: Ctrl K, or the slash key ---- */
var dlg,box,list,none,hits=[],at=0,loading=false;
function load(){if(window.TO_FIND||loading)return;loading=true;var s=doc.createElement("script");s.src=up+"look/search.js";s.onload=function(){loading=false;look()};s.onerror=function(){loading=false;s.remove();look()};doc.head.appendChild(s)}
function plain(s){return s.replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
var SMALL=" a an and any are at be can do does for from get has have how i if in is it its me much my not of on or so that the there this to was what when where which who why will with you your ";
/* the words that count in what was typed, a plural without its s; when none do, all of them */
function terms(q){var w=q.toLowerCase().replace(/[?!.,;:"'()\u2019]/g," ").split(/\s+/).filter(Boolean),k=w.filter(function(x){return x.length>1&&SMALL.indexOf(" "+x+" ")<0});return (k.length?k:w).map(function(x){return x.length>3?x.replace(/([^s])s$/,"$1"):x})}
function light(s,ws){var w=ws.filter(function(x){return x.length>1}).map(function(x){return x.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")});
 return w.length?s.split(new RegExp("("+w.join("|")+")","ig")).map(function(x,i){return i%2?"<mark>"+plain(x)+"</mark>":plain(x)}).join(""):plain(s)}
function cut(x,k){var e=k+165;if(e>=x.length)return x.slice(k);return x.slice(k,x.lastIndexOf(" ",e))+"\u2026"}
/* each page once, with its best section; only the pages that hold the most of the words */
function look(){var ws=terms(box.value),out=[],most=0;hits=[];at=0;
 if(!window.TO_FIND){none.hidden=false;none.textContent=loading?"Loading\u2026":"The search didn't load. Close it and open it again.";return}
 if(ws.length)window.TO_FIND.forEach(function(p){var best=null,t=p.t.toLowerCase();p.s.forEach(function(s,k){var h=s[1].toLowerCase(),x=s[2].toLowerCase(),n=0,m=0;
   ws.forEach(function(w){var i=t.indexOf(w),v=(i===0||(i===1&&t[0]==="/")?14:i>0?9:0)+(p.k&&p.k.indexOf(w)>=0?12:0)+(h.indexOf(w)>=0?6:0)+Math.min(3,x.split(w).length-1);n+=v;if(v)m++});
   n+=(k===0?2:0)-(p.g==="Skill"?2:p.g==="Agent"?6:0);if(m&&(!best||m>best.m||(m===best.m&&n>best.n)))best={m:m,n:n,p:p,s:s}});
  if(best){out.push(best);most=Math.max(most,best.m)}});
 hits=out.filter(function(h){return h.m===most}).sort(function(a,b){return b.n-a.n}).slice(0,10);
 list.innerHTML=hits.map(function(h,i){var x=h.s[2],l=x.toLowerCase(),f=ws.map(function(w){return l.indexOf(w)}).filter(function(n){return n>=0}),k=f.length?Math.max(0,Math.min.apply(null,f)-50):0;if(k)k=x.indexOf(" ",k)+1;
  return '<li role="option" id="fd-'+i+'" aria-selected="'+(i===0)+'"><a href="'+up+h.p.u+(h.s[0]?"#"+h.s[0]:"")+'" tabindex="-1"><small>'+plain(h.p.g)+"</small><b>"+light(h.p.t,ws)+(h.s[1]?" <i>\u203a "+light(h.s[1],ws)+"</i>":"")+"</b><p>"+(k?"\u2026":"")+light(cut(x,k),ws)+"</p></a></li>"}).join("");
 none.hidden=!!hits.length;none.textContent=ws.length?"Nothing found. Try one word, such as budget, merge or timer.":"Type what you're looking for: budget, merge, timer, f-setup";
 box.setAttribute("aria-activedescendant",hits.length?"fd-0":"")}
function pick(n){if(!hits.length)return;at=(n+hits.length)%hits.length;all("li",list).forEach(function(li,i){li.setAttribute("aria-selected",i===at);if(i===at)li.scrollIntoView({block:"nearest"})});box.setAttribute("aria-activedescendant","fd-"+at)}
function find(){if(!dlg){dlg=doc.createElement("dialog");dlg.className="fd";dlg.setAttribute("aria-label","Search");
  dlg.innerHTML='<div class="haz" role="presentation"></div><input type="search" placeholder="Search the docs" aria-label="Search the docs" role="combobox" aria-expanded="true" aria-controls="fd-list" autocomplete="off" spellcheck="false"><ul id="fd-list" role="listbox" aria-label="Results"></ul><p class="fn"></p>';
  doc.body.appendChild(dlg);box=dlg.querySelector("input");list=dlg.querySelector("ul");none=dlg.querySelector(".fn");box.addEventListener("input",look);
  box.addEventListener("keydown",function(e){if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();pick(at+(e.key==="ArrowDown"?1:-1))}
   else if(e.key==="Enter"){var a=list.querySelector('[aria-selected="true"] a');if(a){e.preventDefault();dlg.close();location.href=a.href}}});
  dlg.addEventListener("click",function(e){if(e.target===dlg||(e.target.closest&&e.target.closest("a")))dlg.close()})}
 load();doc.dispatchEvent(new Event("menu-close"));if(!dlg.open)dlg.showModal();box.select();look()}
all("[data-find]").forEach(function(b){b.addEventListener("click",find)});
doc.addEventListener("keydown",function(e){if(!e.key)return;if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="k"){e.preventDefault();find()}
 else if(e.key==="/"&&!e.ctrlKey&&!e.metaKey&&!/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)&&!(dlg&&dlg.open)){e.preventDefault();find()}});

/* ---- a page in a frame follows the theme ---- */
var frames=all(".wide iframe,.piece iframe");
function theme(){var t=root.getAttribute("data-theme")||(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light");frames.forEach(function(f){try{f.contentWindow.postMessage({theme:t},"*")}catch(e){}
 try{f.contentDocument.documentElement.setAttribute("data-theme",t)}catch(e){}})}
if(frames.length){ frames.forEach(function(f){f.addEventListener("load",theme)});new MutationObserver(theme).observe(root,{attributes:true,attributeFilter:["data-theme"]})}
})();
