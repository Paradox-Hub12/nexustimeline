(function(){
var root=document.querySelector('[data-bw-atlas]');if(!root)return;
var map=root.querySelector('.bw-map'),read=root.querySelector('.bw-readout'),items=[].slice.call(root.querySelectorAll('.bw-item')),btns=[].slice.call(root.querySelectorAll('.bw-key button')),input=root.querySelector('#bw-q'),count=root.querySelector('#bw-count'),kind='';
function show(a){read.innerHTML='';var s=document.createElement('strong');s.textContent=a.getAttribute('aria-label');var p=document.createElement('span');p.textContent=a.dataset.info;read.appendChild(s);read.appendChild(p);}
[].forEach.call(map.querySelectorAll('a'),function(a){a.addEventListener('mouseenter',function(){show(a)});a.addEventListener('focus',function(){show(a)})});
function apply(){var q=(input.value||'').trim().toLowerCase(),n=0;items.forEach(function(i){var ok=(!kind||i.dataset.kind===kind)&&(!q||i.dataset.search.indexOf(q)>-1);i.hidden=!ok;if(ok)n++});
var f=!!(kind||q);map.classList.toggle('is-filtered',f);var on={};items.forEach(function(i){if(!i.hidden)on[i.dataset.n]=1});[].forEach.call(map.querySelectorAll('a'),function(a){a.classList.toggle('on',!!on[a.dataset.n])});
count.textContent=n+(n===1?' place':' places');}
btns.forEach(function(b){b.addEventListener('click',function(){kind=kind===b.dataset.kind?'':b.dataset.kind;btns.forEach(function(x){x.setAttribute('aria-pressed',String(x.dataset.kind===kind))});apply()})});
input.addEventListener('input',apply);root.querySelector('.bw-search').hidden=false;
})();
