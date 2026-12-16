/* Progressive enhancement: all evidence remains readable without JS. */
(()=>{'use strict';
const root=document.getElementById('reported-opening-story');if(!root)return;
const controls=root.querySelector('[data-story-controls]'),select=root.querySelector('[data-story-filter]'),status=root.querySelector('[data-story-status]');
const sections=Array.from(root.querySelectorAll('[data-story-topic]'));if(!controls||!select||!status||!sections.length)return;
function apply(){const value=select.value;let shown=0;for(const section of sections){const visible=value==='all'||section.dataset.storyTopic===value;section.hidden=!visible;if(visible)shown++;}status.textContent=shown+' of '+sections.length+' evidence topics shown.';}
select.addEventListener('change',apply);controls.hidden=false;apply();
})();
