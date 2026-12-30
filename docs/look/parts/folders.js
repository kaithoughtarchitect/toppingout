(function(){var o=document.getElementById("roles");if(!o)return;var ok={crew:["fb","mb"],yes:["up","lv"]};
function all(s){return[].slice.call(o.querySelectorAll(s))}
function set(k,v,save){o.setAttribute("data-"+k,v);all('[data-set="'+k+'"]').forEach(function(b){b.setAttribute("aria-pressed",b.getAttribute("data-v")===v?"true":"false")});
if(save)try{localStorage.setItem("to-"+k,v)}catch(e){}}
Object.keys(ok).forEach(function(k){var v=ok[k][0];try{var s=localStorage.getItem("to-"+k);if(ok[k].indexOf(s)>0)v=s}catch(e){}set(k,v,false)});
o.addEventListener("click",function(e){if(!e.target.closest)return;var b=e.target.closest("[data-set]");if(b){set(b.getAttribute("data-set"),b.getAttribute("data-v"),true);return}
b=e.target.closest("[data-hostset]");if(b){o.setAttribute("data-host",b.getAttribute("data-hostset"));all("[data-hostset]").forEach(function(x){x.setAttribute("aria-pressed",x===b?"true":"false")});return}
var rt=e.target.closest(".rv [data-rtab]"),op=e.target.closest("[data-open]"),t=o.querySelector(".tabs"),d=o.querySelector(".desk");
if(t&&d&&(rt?t.getBoundingClientRect().top<0:op&&matchMedia("(min-width:1001px)").matches&&d.getBoundingClientRect().top<0))t.scrollIntoView()});
var tl=o.querySelector("[role=tablist]");if(tl)tl.addEventListener("keydown",function(e){if(e.altKey||e.ctrlKey||e.metaKey)return;var ts=all("[role=tab]"),i=ts.indexOf(document.activeElement),
n=e.key==="ArrowRight"?i+1:e.key==="ArrowLeft"?i-1:e.key==="Home"?0:e.key==="End"?ts.length-1:-2;if(i<0||n===-2)return;e.preventDefault();e.stopPropagation();n=(n+ts.length)%ts.length;ts[n].focus();ts[n].click()})})();
