/* P4: derived local badges, aggregate sharing, no account or additional storage. */
(()=>{
'use strict';
const root=document.querySelector('[data-nux-achievements]');if(!root)return;
const $=s=>root.querySelector(s),grid=$('#nux-achieve-grid'),status=$('#nux-achieve-status'),select=$('#nux-badge-select'),preview=$('#nux-badge-text'),download=$('#nux-badge-download'),copy=$('#nux-badge-copy'),message=$('#nux-badge-message');
const rows=window.NEXUS_CATALOG||[],bank=window.NEXUS_DAILY?.questions||[],today=new Date().toISOString().slice(0,10),year=Number(today.slice(0,4));
const groups=[{"id":"infinity-saga","name":"Infinity Saga","symbol":"IS","color":"#ffdf72","description":"All released MCU Phase 1–3 catalogue entries.","group":"MCU","phases":[1,2,3]},{"id":"multiverse-saga","name":"Multiverse Saga","symbol":"MS","color":"#d9d0ff","description":"All currently released MCU Phase 4–6 catalogue entries.","group":"MCU","phases":[4,5,6]},{"id":"x-men","name":"Mutant archive","symbol":"X","color":"#b9f3df","description":"All released titles in the Fox X-Men catalogue group.","group":"Fox's X-Men universe"},{"id":"fantastic-four","name":"Fantastic collection","symbol":"4","color":"#8abaff","description":"Released films in the Fantastic Four catalogue group plus First Steps.","group":"Fox's Fantastic Four","extra":["movies/the-fantastic-four-first-steps/"]},{"id":"spider-man","name":"Spider legacy","symbol":"S","color":"#ffb9cc","description":"Released Sony Spider-Man and animated Spider-Verse catalogue titles, plus MCU solo Spider-Man films.","groups":["Sony's Spider-Man films","Sony's Spider-Man Universe","Spider-Verse (animated)"],"extra":["movies/spider-man-homecoming/","movies/spider-man-far-from-home/","movies/spider-man-no-way-home/","movies/spider-man-brand-new-day/"]}],milestones=[{"id":"first","name":"First step","symbol":"01","target":1},{"id":"five","name":"Explorer","symbol":"05","target":5},{"id":"ten","name":"Story seeker","symbol":"10","target":10},{"id":"twenty-five","name":"Nexus traveler","symbol":"25","target":25},{"id":"fifty","name":"Archive veteran","symbol":"50","target":50},{"id":"hundred","name":"Centurion","symbol":"100","target":100}],learn=[{"id":"daily-five","name":"Daily detective","symbol":"D5","target":5,"metric":"dailyCorrect","description":"Answer five daily challenges correctly."},{"id":"practice-five","name":"Academy explorer","symbol":"A5","target":5,"metric":"rounds","description":"Complete five practice rounds."},{"id":"perfect-three","name":"Sharp mind","symbol":"P3","target":3,"metric":"perfect","description":"Complete three perfect practice rounds; short rounds also qualify."}];
const released=x=>typeof x.date==='string'&&(x.date.length===10?x.date<=today:parseInt(x.date,10)<year);
const available=rows.filter(released);
let storageIssue=false,active=[];
function read(key){try{const v=JSON.parse(localStorage.getItem(key)||'{}');return v&&typeof v==='object'&&!Array.isArray(v)?v:{};}catch(_){storageIssue=true;return {};}}
function integer(v){return Number.isSafeInteger(v)&&v>=0?v:0;}
function validDate(d){return /^\d{4}-\d{2}-\d{2}$/.test(d)&&d<=today&&!Number.isNaN(Date.parse(d))&&new Date(d+'T00:00:00Z').toISOString().slice(0,10)===d;}
function calculate(){
 storageIssue=false;
 const state=window.NEXUS_DISCOVERY_STATE?.()||read('nexus-v3-watch-v1');
 const watched=new Set(Array.isArray(state.watched)?state.watched:[]);
 const n=available.filter(x=>watched.has(x.path)).length;
 const daily=read('nexus-v4-trivia-v1'),practice=read('nexus-v8-practice-v1');
 const dailyCorrect=Object.entries(daily).filter(([d,r])=>validDate(d)&&r&&Number.isInteger(r.question)&&bank[r.question]&&Number.isInteger(r.choice)&&r.choice===bank[r.question][2]).length;
 const rounds=integer(practice.rounds),perfect=Math.min(rounds,integer(practice.perfect));
 const metrics={dailyCorrect,rounds,perfect};
 const viewing=milestones.map(b=>({...b,current:n,category:'Viewing milestones',description:'Mark '+b.target+' released catalogue '+(b.target===1?'title':'titles')+' watched.',color:'#ffdf72'}));
 const franchises=groups.map(b=>{const matches=available.filter(x=>(b.extra||[]).includes(x.path)||((b.groups||[b.group]).includes(x.group)&&(!b.phases||b.phases.includes(x.phase))));return {...b,current:matches.filter(x=>watched.has(x.path)).length,target:matches.length,category:'Catalogue completion'};});
 const learning=learn.map(b=>({...b,current:metrics[b.metric],category:'Learning achievements',color:'#b9f3df'}));
 return [...viewing,...franchises,...learning].map(b=>({...b,earned:b.target>0&&b.current>=b.target}));
}
function el(tag,text,cls){const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x;}
function renderBadge(b){const card=el('article',undefined,'nux-badge');card.dataset.badge=b.id;card.dataset.earned=String(b.earned);card.style.setProperty('--badge-color',b.color);
 const symbol=el('span',b.symbol,'nux-badge-symbol');symbol.setAttribute('aria-hidden','true');
 const info=el('div',undefined,'nux-badge-info');info.append(el('span',b.earned?'Earned':'In progress','nux-badge-state'),el('h4',b.name),el('p',b.description));
 const p=el('progress');p.max=Math.max(1,b.target);p.value=Math.min(b.current,p.max);p.setAttribute('aria-label',b.name+' progress');info.append(p,el('p',b.target?Math.min(b.current,b.target)+' / '+b.target:'No released entries','nux-badge-count'));
 card.append(symbol,info);return card;}
function shareUpdate(){const b=active.find(x=>x.id===select.value&&x.earned);download.disabled=copy.disabled=!b;preview.value=b?'My Nexus milestone: '+b.name+'\n'+Math.min(b.current,b.target)+' / '+b.target+' · '+b.category+'\nLocal progress snapshot · '+today+' UTC\nBuild yours: https://nexustimeline.com/my-nexus/':'';message.textContent='';}
function render(){const selected=select.value;active=calculate();const earned=active.filter(b=>b.earned);status.textContent=earned.length+' of '+active.length+' badges earned.'+(storageIssue?' Some local records could not be read.':'');grid.replaceChildren();
 for(const category of ['Viewing milestones','Catalogue completion','Learning achievements']){const section=el('section',undefined,'nux-badge-group'),cards=el('div',undefined,'nux-badge-grid');section.append(el('h3',category));cards.append(...active.filter(b=>b.category===category).map(renderBadge));section.append(cards);grid.append(section);}
 select.replaceChildren();if(earned.length){for(const b of earned){const o=el('option',b.name);o.value=b.id;select.append(o);}if(earned.some(b=>b.id===selected))select.value=selected;}else{const o=el('option','No badges earned yet');o.value='';select.append(o);}select.disabled=!earned.length;shareUpdate();
}
select.addEventListener('change',shareUpdate);
copy.addEventListener('click',async()=>{if(!preview.value)return;try{await navigator.clipboard.writeText(preview.value);message.textContent='Summary copied.';}catch(_){preview.focus();preview.select();message.textContent='Summary selected. Copy it using your device.';}});
download.addEventListener('click',()=>{const b=active.find(x=>x.id===select.value&&x.earned);if(!b)return;const c=el('canvas');c.width=1080;c.height=1080;const g=c.getContext('2d');if(!g){message.textContent='Image creation unavailable.';return;}
 g.fillStyle='#fff7df';g.fillRect(0,0,1080,1080);g.lineWidth=5;g.strokeStyle='#171721';g.strokeRect(32,32,1016,1016);g.fillStyle='#171721';g.fillRect(58,58,964,130);
 const text=(s,size,x,y,color='#171721',weight='bold',max=900)=>{g.font=weight+' '+size+'px sans-serif';g.fillStyle=color;g.fillText(s,x,y,max);};
 text('NEXUS TIMELINE / MY MILESTONE',40,86,135,'#fff7df');g.fillStyle=b.color;g.fillRect(315,230,450,310);g.strokeRect(315,230,450,310);g.textAlign='center';text(b.symbol,155,540,425,'#171721','bold',390);text(b.name,65,540,645);text(Math.min(b.current,b.target)+' / '+b.target,58,540,730);text(b.category,30,540,795,'#49434a');text('Local progress snapshot · '+today+' UTC',26,540,896,'#49434a','normal');text('nexustimeline.com',36,540,980,'#8f2525');g.textAlign='left';
 c.toBlob(blob=>{if(!blob){message.textContent='Could not create the badge card.';return;}const u=URL.createObjectURL(blob),a=el('a');a.href=u;a.download='nexus-badge-'+b.id+'.png';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),3000);message.textContent='Badge card created.';},'image/png');
});
document.addEventListener('nexus:watch-change',render);addEventListener('storage',render);render();
})();
