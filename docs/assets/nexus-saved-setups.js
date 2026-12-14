/* O6B / P1: reusable viewing setups; explicit local-only saves. */
(()=>{
'use strict';
const KEY='nexus-viewing-setups-v1',ORIGIN='https://nexustimeline.com',MAX=8;
const fields={"hours":"n5-hours","sessions":"n5-days","format":"n5-format","estimate":"n5-estimate","film":"n5-film","season":"n5-season","episode":"n5-episode","special":"n5-special","hide":"n3-unwatched"};
const labels={"release":"MCU release order","story":"MCU story order","infinity":"Infinity Saga","multiverse":"Multiverse Saga","essential":"Curated essentials","doomsday-avengers":"Avengers recap route","doomsday-xmen":"X-Men recap route","doomsday-f4":"Fantastic Four recap route","doomsday-multiverse":"Multiverse essentials","doomsday-disney":"Doomsday · Disney guide (16 entries)","doomsday-quick":"Doomsday · short core route","doomsday-combined":"Doomsday · all three perspectives","spider-crossovers":"Three live-action Spider-Men","spider-animation":"Animated Spider-Verse","fantastic-adaptations":"Fantastic Four adaptations","saved-only":"My saved watchlist","journey-encyclopedia-space-stone":"Space Stone","journey-encyclopedia-mind-stone":"Mind Stone","journey-encyclopedia-reality-stone":"Reality Stone","journey-encyclopedia-power-stone":"Power Stone","journey-encyclopedia-time-stone":"Time Stone","journey-encyclopedia-soul-stone":"Soul Stone","journey-encyclopedia-lokis-scepter":"Loki’s scepter","journey-encyclopedia-the-orb":"The Orb","journey-encyclopedia-nano-gauntlet":"Nano Gauntlet","journey-encyclopedia-cloak-of-levitation":"Cloak of Levitation","journey-encyclopedia-yaka-arrow":"Yaka arrow","journey-encyclopedia-kimoyo-beads":"Kimoyo beads","journey-encyclopedia-heart-shaped-herb":"Heart-shaped herb","journey-encyclopedia-black-panther-suit":"Black Panther suit","journey-encyclopedia-iron-man-armor":"Iron Man armor","journey-encyclopedia-war-machine-armor":"War Machine armor","journey-encyclopedia-widows-bite":"Widow’s Bite","journey-encyclopedia-bucky-metal-arm":"Bucky Barnes’s prosthetic arm","journey-encyclopedia-ant-man-suit":"Ant-Man suit","journey-encyclopedia-wasp-suit":"Wasp suit","journey-encyclopedia-tempad":"TemPad","journey-encyclopedia-pruning-baton":"TVA pruning baton","journey-encyclopedia-gungnir":"Gungnir","journey-encyclopedia-eternal-flame":"Eternal Flame","journey-encyclopedia-mjolnir":"Mjölnir","journey-encyclopedia-stormbreaker":"Stormbreaker","journey-encyclopedia-captain-america-shield":"Captain America’s shield","journey-encyclopedia-tesseract":"Tesseract","journey-encyclopedia-infinity-gauntlet":"Infinity Gauntlet","journey-encyclopedia-eye-of-agamotto":"Eye of Agamotto","journey-encyclopedia-darkhold":"Darkhold","journey-encyclopedia-cerebro":"Cerebro","journey-encyclopedia-stryker-cerebro":"Stryker's Cerebro","journey-encyclopedia-quantum-gate-2015":"Quantum Gate · 2015","journey-encyclopedia-sentinels":"Sentinels","journey-characters-iron-man":"Tony Stark · Iron Man","journey-characters-captain-america-steve-rogers":"Steve Rogers · Captain America","journey-characters-captain-america-sam-wilson":"Sam Wilson · Captain America","journey-characters-loki":"Loki","journey-characters-scarlet-witch":"Wanda Maximoff","journey-characters-vision":"Vision","journey-characters-doctor-strange":"Stephen Strange","journey-characters-thor":"Thor","journey-characters-black-widow":"Natasha Romanoff","journey-characters-shuri":"Shuri","journey-characters-spider-man":"Peter Parker · Tom Holland","journey-characters-spider-man-tobey-maguire":"Peter Parker · Tobey Maguire","journey-characters-spider-man-andrew-garfield":"Peter Parker · Andrew Garfield","journey-characters-mister-fantastic":"Reed Richards","journey-characters-invisible-woman":"Sue Storm","journey-characters-beast":"Beast · Hank McCoy","journey-characters-professor-x":"Professor X · Charles Xavier","journey-characters-magneto":"Magneto · Erik Lehnsherr","journey-characters-wolverine":"Wolverine · Logan","journey-characters-mystique":"Mystique · Raven","journey-characters-winter-soldier":"Bucky Barnes · Winter Soldier"};
const allowed=new Set(Object.keys(labels).filter(x=>x!=='saved-only'));
const $=s=>document.querySelector(s);
const range={hours:[1,24,.5],sessions:[1,30,1],film:[15,300,1],season:[30,1440,1],episode:[5,180,1],special:[10,300,1]};
function validSetup(value){
    if(!value||typeof value!=='object'||!allowed.has(value.route))return null;
    const out={route:value.route};
    for(const k of Object.keys(fields)){
        const v=value[k];
        if(k==='format'){if(!['all','Film'].includes(v))return null;out[k]=v;}
        else if(k==='estimate'||k==='hide'){if(v!=='0'&&v!=='1')return null;out[k]=v;}
        else{const r=range[k];if(typeof v!=='string'||!/^\d+(?:\.\d+)?$/.test(v))return null;const n=Number(v);if(n<r[0]||n>r[1]||Math.abs((n-r[0])/r[2]-Math.round((n-r[0])/r[2]))>1e-8)return null;out[k]=String(n);}
    }
    return out;
}
function identity(setup){return JSON.stringify(setup);}
function url(setup){const u=new URL('/watch-planner/',ORIGIN);u.searchParams.set('route',setup.route);u.searchParams.set('setup','1');for(const k of Object.keys(fields))u.searchParams.set(k,setup[k]);return u.href;}
function read(){
    try{const raw=JSON.parse(localStorage.getItem(KEY)||'[]');if(!Array.isArray(raw))return [];const rows=[],seen=new Set();for(const row of raw){const s=validSetup(row);if(!s||seen.has(identity(s)))continue;seen.add(identity(s));rows.push(s);if(rows.length>=MAX)break;}return rows;}catch(_){return [];}
}
function write(rows){try{localStorage.setItem(KEY,JSON.stringify(rows));return true;}catch(_){return false;}}
function current(){
    const route=$('#n3-plan');if(!route)return null;
    const s={route:route.value};
    for(const [k,id] of Object.entries(fields)){const el=$('#'+id);if(!el||!el.checkValidity())return null;s[k]=el.type==='checkbox'?(el.checked?'1':'0'):el.value;}
    return validSetup(s);
}
const input=$('#nux-plan-link'),message=$('#nux-plan-message'),copy=$('#nux-plan-copy'),pin=$('#nux-plan-pin');
function update(){
    if(!input)return;
    const s=current();input.value=s?url(s):'';
    copy.disabled=pin.disabled=!s;
    if(!s){message.textContent=$('#n3-plan').value==='saved-only'?'Your personal watchlist is not a portable route. Choose a public route to share or save a setup.':'Enter valid viewing allowances to create a setup link.';return;}
    message.textContent=read().some(r=>identity(r)===identity(s))?'This setup is saved in this browser.':'Only the selected route and allowances are included in the link.';
}
if(input){
    for(const id of ['n3-plan',...Object.values(fields)]){const el=$('#'+id);el?.addEventListener('input',update);el?.addEventListener('change',update);}
    for(const id of ['n38-quick','n38-week','n38-reset'])$('#'+id)?.addEventListener('click',update);
    copy.addEventListener('click',async()=>{if(!input.value)return;try{await navigator.clipboard.writeText(input.value);message.textContent='Setup link copied.';}catch(_){input.focus();input.select();message.textContent='Link selected. Copy it using your device.';}});
    pin.addEventListener('click',()=>{const s=current();if(!s)return;const rows=read();if(rows.some(r=>identity(r)===identity(s))){message.textContent='This setup is already saved.';return;}if(rows.length>=MAX){message.textContent='Eight setups saved. Remove one in My Nexus before saving another.';return;}message.textContent=write([s,...rows])?'Setup saved in this browser.':'Browser storage unavailable; copy the setup link instead.';});
    update();
}
function make(tag,text,cls){const el=document.createElement(tag);if(text)el.textContent=text;if(cls)el.className=cls;return el;}
const host=$('#nux-saved-list'),savedMessage=$('#nux-saved-message');
function render(){
    if(!host)return;
    const rows=read();host.replaceChildren();
    if(!rows.length){host.append(make('p','No saved setups yet. Build a route in the planner and save it here.'));return;}
    for(const s of rows){const item=make('article',null,'nux-saved-item'),info=make('div'),title=make('h3',labels[s.route]),detail=make('p',s.sessions+' sessions × '+s.hours+'h · '+(s.format==='Film'?'Films only':'All formats')+' · '+(s.estimate==='1'?'Estimates allowed':'Verified timings only'));info.append(title,detail);
        const actions=make('div',null,'nux-saved-actions'),a=make('a','Open setup','btn primary'),b=make('button','Remove','btn');a.href=url(s);b.type='button';b.setAttribute('aria-label','Remove '+labels[s.route]+' setup');b.addEventListener('click',()=>{if(write(read().filter(x=>identity(x)!==identity(s)))){render();savedMessage.textContent='Setup removed.';}else savedMessage.textContent='Browser storage unavailable.';});actions.append(a,b);item.append(info,actions);host.append(item);
    }
}
render();
$('#nux-clear-setups')?.addEventListener('click',()=>{if(!confirm('Clear your saved viewing setups? Watched titles and watchlist will not change.'))return;savedMessage.textContent=write([])?'Saved viewing setups cleared.':'Browser storage unavailable.';});
addEventListener('storage',e=>{if(e.key===KEY||e.key===null){render();update();}});
})();
