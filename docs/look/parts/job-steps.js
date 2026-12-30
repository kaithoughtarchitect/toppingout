(function(){var o=document.getElementById("order");if(!o)return;var ok={crew:["fb","mb"],yes:["up","lv"]};
function set(k,v,save){o.setAttribute("data-"+k,v);[].forEach.call(o.querySelectorAll('[data-set="'+k+'"]'),function(b){b.setAttribute("aria-pressed",b.getAttribute("data-v")===v?"true":"false")});
if(save)try{localStorage.setItem("to-"+k,v)}catch(e){}}
Object.keys(ok).forEach(function(k){var v=ok[k][0];try{var s=localStorage.getItem("to-"+k);if(ok[k].indexOf(s)>0)v=s}catch(e){}set(k,v,false)});
o.addEventListener("click",function(e){if(!e.target.closest)return;var b=e.target.closest("[data-set]");if(b){set(b.getAttribute("data-set"),b.getAttribute("data-v"),true);return}
if(e.target.closest(".rv [data-open]")&&matchMedia("(min-width:1001px)").matches){var t=o.querySelector(".tabs");if(t&&t.getBoundingClientRect().top<0)t.scrollIntoView()}})})();
