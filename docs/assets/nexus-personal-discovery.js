/* P2: local, explainable discovery from the existing catalogue and story indexes. */
(()=>{
'use strict';
const root=document.querySelector('[data-nux-personal]');
if(!root)return;
const $=s=>root.querySelector(s), scope=$('#nux-discovery-scope'), status=$('#nux-discovery-status'), watchHost=$('#nux-discovery-watch'), guideHost=$('#nux-discovery-guides');
const rows=window.NEXUS_CATALOG||[], byPath=new Map(rows.map(r=>[r.path,r])), seasons=window.NEXUS_EPISODES||{};
const today=new Date().toISOString().slice(0,10),year=Number(today.slice(0,4));
const released=x=>typeof x.date==='string'&&(x.date.length===10?x.date<=today:parseInt(x.date,10)<year);
const allowed=x=>{const s=scope.value,g=x.group;
    if(s==='all')return true;
    if(s==='mcu')return g==='MCU';
    if(s==='xmen')return g==="Fox's X-Men universe";
    if(s==='f4')return g==="Fox's Fantastic Four"||x.path==='movies/the-fantastic-four-first-steps/';
    if(s==='spider')return ["Sony's Spider-Man films","Sony's Spider-Man Universe","Spider-Verse (animated)"].includes(g)||['movies/spider-man-homecoming/','movies/spider-man-far-from-home/','movies/spider-man-no-way-home/','movies/spider-man-brand-new-day/'].includes(x.path);
    return !['MCU',"Fox's X-Men universe","Fox's Fantastic Four","Sony's Spider-Man films","Sony's Spider-Man Universe","Spider-Verse (animated)"].includes(g);
};
const order=(a,b)=>String(a.date).localeCompare(String(b.date))||a.title.localeCompare(b.title);
const safe=p=>typeof p==='string'&&/^(movies|shows|characters|encyclopedia|places)\/[a-z0-9-]+\/$/.test(p);
const configs={character:{label:'Character journey',hub:'/character-journeys/'},artifact:{label:'Artifact history',hub:'/artifact-histories/'},event:{label:'Story event',hub:'/marvel-events/'}};
let guides=[],loading=true,loadError=false;
function el(tag,text,cls){const node=document.createElement(tag);if(text!==undefined)node.textContent=text;if(cls)node.className=cls;return node;}
function anchor(label,url,cls){const node=el('a',label,cls);node.href=url;return node;}
function card(title,label,reason,url,path){const node=el('article',undefined,'nux-personal-card');if(path)node.dataset.discoveryPath=path;node.append(el('span',label,'eyebrow'),el('h4'));node.querySelector('h4').append(anchor(title,url));node.append(el('p',reason));return node;}
function grid(host,title,nodes){const section=el('section',undefined,'nux-personal-group');section.append(el('h3',title));const g=el('div',undefined,'nux-personal-grid');g.append(...nodes);section.append(g);host.append(section);}
function snapshot(){try{return window.NEXUS_DISCOVERY_STATE?.()||{watched:[],saved:[],episodes:{}};}catch(_){return {watched:[],saved:[],episodes:{}};}}
function show(){
    const state=snapshot(),watched=new Set(state.watched),saved=new Set(state.saved),scoped=rows.filter(x=>released(x)&&allowed(x)).sort(order),pending=scoped.filter(x=>!watched.has(x.path)),seen=scoped.filter(x=>watched.has(x.path)),seenSet=new Set(seen.map(x=>x.path));
    watchHost.replaceChildren();guideHost.replaceChildren();
    status.textContent=seen.length+' of '+scoped.length+' released catalogue titles marked watched in this selection.';
    const used=new Set(),cards=[];
    for(const x of pending){
        const count=seasons[x.path]?.count,es=Array.isArray(state.episodes?.[x.path])?state.episodes[x.path]:[];
        if(!count||!es.length||es.length>=count)continue;
        const next=Array.from({length:count},(_,i)=>i+1).find(n=>!es.includes(n));if(!next)continue;
        cards.push(card(x.title,'Continue watching',es.length+' of '+count+' episodes marked watched · next episode '+next,'/'+x.path,x.path));used.add(x.path);if(cards.length>=2)break;
    }
    for(const x of pending.filter(x=>saved.has(x.path)&&!used.has(x.path))){
        if(cards.length>=4)break;cards.push(card(x.title,'From your watchlist','You saved this released title for later.','/'+x.path,x.path));used.add(x.path);
    }
    const connectionCounts=new Map();
    for(const g of guides){
        const matches=g.titles.filter(p=>seenSet.has(p));if(!matches.length)continue;
        for(const p of g.titles){if(watched.has(p)||!byPath.has(p))continue;
            const old=connectionCounts.get(p);
            if(!old||matches.length>old.count)connectionCounts.set(p,{count:matches.length,guide:g.name,seen:byPath.get(matches[0]).title});
        }
    }
    const recommendations=pending.filter(x=>!used.has(x.path)).map(x=>({x,connection:connectionCounts.get(x.path),groupCount:seen.filter(y=>y.group===x.group).length}));
    recommendations.sort((a,b)=>(b.connection?.count||0)-(a.connection?.count||0)||b.groupCount-a.groupCount||((scope.value==='all'&&!seen.length)?Number(b.x.group==='MCU')-Number(a.x.group==='MCU'):0)||order(a.x,b.x));
    for(const {x,connection,groupCount} of recommendations.slice(0,3)){
        const why=connection?'Shares a registered guide connection with '+connection.seen+' ('+connection.guide+').':groupCount?'Continue exploring a continuity in which you have marked titles watched.':'A released title in your selected catalogue, ordered as a starting point.';
        cards.push(card(x.title,connection?'Connected next watch':groupCount?'More in this continuity':'Start exploring',why,'/'+x.path,x.path));
    }
    if(cards.length)grid(watchHost,'Your next watches',cards);
    else watchHost.append(el('p',scoped.length?'You have marked every released title in this selection watched. Explore the references below.':'No released titles in this selection.'));
    if(loading){guideHost.append(el('p','Loading public guide connections…'));return;}
    if(loadError)guideHost.append(el('p','Some guide connections are unavailable. You can still browse the archive.'));
    const scored=guides.map(g=>({...g,matched:g.titles.filter(p=>seenSet.has(p))})).filter(g=>g.matched.length).sort((a,b)=>b.matched.length-a.matched.length||a.name.localeCompare(b.name));
    const guideCards=[];
    for(const [kind,cfg] of Object.entries(configs)){
        const candidates=scored.filter(g=>g.kind===kind).slice(0,2);
        if(!candidates.length){
            guideCards.push(card('Browse '+cfg.label.toLowerCase()+'s',cfg.label,seen.length?'No matched guide in this category yet. Browse the full collection.':'Mark a title watched to see registered connections here.',cfg.hub));continue;
        }
        for(const g of candidates){
            const unseen=g.titles.filter(p=>byPath.has(p)&&!watched.has(p)).length;
            const reason='Connected to '+g.matched.length+' watched title'+(g.matched.length===1?'':'s')+' in this selection.'+(unseen?' Includes '+unseen+' other connected catalogue title'+(unseen===1?'':'s')+' not marked watched.':' All registered catalogue connections are marked watched.');
            guideCards.push(card(g.name,cfg.label,reason,cfg.hub+'?entry='+encodeURIComponent(g.id),g.id));
        }
    }
    const g=el('div',undefined,'nux-personal-grid');g.append(...guideCards);guideHost.append(g);
}
function journey(x,kind){return {id:x.id,name:x.name,kind,titles:[...new Set([...(x.viewing||[]),...(x.tracks||[]).flatMap(t=>(t.steps||[]).map(s=>s.title).filter(Boolean))])].filter(p=>byPath.has(p))};}
function usable(x){return safe(x.id)&&typeof x.name==='string'&&x.titles.length;}
async function load(){
    const requests=await Promise.allSettled(['/assets/nexus-journeys.json','/assets/nexus-events-atlas.json'].map(async p=>{const r=await fetch(p);if(!r.ok)throw Error('Guide unavailable');return r.json();}));
    try{if(requests[0].status==='fulfilled'){const x=requests[0].value;guides.push(...x.characters.map(v=>journey(v,'character')).filter(usable),...x.artifacts.map(v=>journey(v,'artifact')).filter(usable));}else loadError=true;}catch(_){loadError=true;}
    try{if(requests[1].status==='fulfilled'){guides.push(...requests[1].value.events.map(v=>({id:v.id,name:v.name,kind:'event',titles:[...new Set(v.screen||[])].filter(p=>byPath.has(p))})).filter(usable));}else loadError=true;}catch(_){loadError=true;}
    loading=false;show();
}
scope.addEventListener('change',show);document.addEventListener('nexus:watch-change',show);show();load();
})();
