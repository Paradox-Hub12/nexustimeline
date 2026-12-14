/* P3: rotating daily discoveries from public archive data. */
(()=>{
'use strict';
const root=document.getElementById('daily-discoveries');if(!root)return;
const $=s=>root.querySelector(s),host=$('#nux-daily-cards'),status=$('#nux-daily-status'),label=$('#nux-discovery-date'),prev=$('#nux-discovery-prev'),next=$('#nux-discovery-next'),todayBtn=$('#nux-discovery-today');
const day=Math.floor(Date.now()/86400000),epoch=Math.floor(Date.parse('2026-12-14')/86400000),mod=(n,m)=>((n%m)+m)%m;
let offset=0,sets={},loaded=false;
const safe=p=>typeof p==='string'&&/^(characters|encyclopedia|places)\/[a-z0-9-]+\/$/.test(p);
const el=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x;};
const configs=[{key:'character',label:'Character journey',hub:'/character-journeys/',source:'characters',offset:0},{key:'artifact',label:'Artifact history',hub:'/artifact-histories/',source:'artifacts',offset:5},{key:'event',label:'Story event',hub:'/marvel-events/',source:'events',offset:9},{key:'location',label:'Marvel location',hub:'/places/',source:'locations',offset:13}];
const dateOf=d=>new Date(d*86400000).toISOString().slice(0,10);
function render(){
 label.textContent=dateOf(day+offset)+' · UTC';prev.disabled=offset<=-6;next.disabled=offset>=0;todayBtn.disabled=offset===0;
 if(!loaded)return;host.replaceChildren();
 for(const cfg of configs){
  const list=sets[cfg.key]||[],item=list.length?list[mod(day+offset-epoch+cfg.offset,list.length)]:null;
  const card=el('article',undefined,'nux-personal-card');card.dataset.dailyKind=cfg.key;card.append(el('span',cfg.label,'eyebrow'));
  const h=el('h3'),a=el('a',item?item.name:'Browse '+cfg.label.toLowerCase()+'s');a.href=item?cfg.hub+'?entry='+encodeURIComponent(item.id):cfg.hub;h.append(a);card.append(h);
  if(item){card.dataset.dailyEntry=item.id;const category=item.type||item.category||item.period;card.append(el('p',category?'Archive context: '+category:'Explore the registered screen-story connections.'));const direct=el('a','Open dossier →','nux-daily-dossier');direct.href='/'+item.id;card.append(direct);}
  else card.append(el('p','This archive is currently unavailable; open the collection to explore.'));
  host.append(card);
 }
 status.textContent=offset===0?'Today’s four archive selections.':Math.abs(offset)+' day'+(offset===-1?'':'s')+' ago · archived selections.';
}
prev.addEventListener('click',()=>{offset=Math.max(-6,offset-1);render();});next.addEventListener('click',()=>{offset=Math.min(0,offset+1);render();});todayBtn.addEventListener('click',()=>{offset=0;render();});
async function load(){const result=await Promise.allSettled(['/assets/nexus-journeys.json','/assets/nexus-events-atlas.json'].map(async p=>{const r=await fetch(p);if(!r.ok)throw Error('Archive unavailable');return r.json();}));
 for(const cfg of configs){const index=['character','artifact'].includes(cfg.key)?0:1,r=result[index],list=r.status==='fulfilled'?r.value[cfg.source]:null;sets[cfg.key]=Array.isArray(list)?list.filter(x=>safe(x.id)&&typeof x.name==='string'):[];}
 loaded=true;render();}
render();load();
})();
