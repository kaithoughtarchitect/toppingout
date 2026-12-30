(function(){var kc=document.getElementById("check");if(!kc)return;
var K="to-kit-3",have={},boxes=[].slice.call(kc.querySelectorAll("input[type=checkbox]")),q=function(s){return kc.querySelector(s)},msg=q(".kc-msg"),miss=q(".kc-miss"),was=-1;
try{have=JSON.parse(localStorage.getItem(K)||"{}")||{}}catch(e){have={}}
function save(){try{localStorage.setItem(K,JSON.stringify(have))}catch(e){}}
function bay(b){return boxes.filter(function(x){return x.dataset.bay===b})}
function left(b){return bay(b).filter(function(x){return !x.checked})}
function names(a){return a.map(function(x){return x.dataset.name}).join(", ")}
function paint(){boxes.forEach(function(x){x.checked=!!have[x.value]});
 var need=bay("need"),nl=left("need"),got=need.length-nl.length,all=!nl.length,any=boxes.some(function(x){return x.checked}),l=left("later");
 q(".kc-n").textContent=got;q(".kc-bar i").style.width=(100*got/need.length)+"%";
 ["later","night"].forEach(function(b){var t=bay(b),o=left(b),m=q('.kc-m[data-bay="'+b+'"]');m.querySelector("b").textContent=(t.length-o.length)+" / "+t.length;m.classList.toggle("full",!o.length)});
 miss.innerHTML="";nl.forEach(function(x){var li=document.createElement("li"),a=document.createElement("a");a.href="#the-kit-to-start";a.textContent=x.dataset.name;li.appendChild(a);miss.appendChild(li)});miss.hidden=all||!any;
 msg.textContent=all?"You have what your first board needs."+(l.length?" For every check, still to add: "+names(l)+".":" And every check is covered."):any?"Still to get, "+nl.length+" of "+need.length+":":"Tick what you already have, and this pass says what is missing.";
 kc.classList.toggle("done",all);if(all&&was>=0&&was<need.length)kc.classList.add("fresh");if(!all)kc.classList.remove("fresh");was=got}
boxes.forEach(function(x){x.addEventListener("change",function(){have[x.value]=x.checked;save();paint()})});
q(".kc-reset").addEventListener("click",function(){have={};save();paint();boxes[0].focus()});paint()})()
